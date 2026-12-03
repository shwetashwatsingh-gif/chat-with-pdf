
import uuid

from database.models import Document, User, ChatSession
from services.auth_service import hash_password
from services.token_service import create_access_token


def create_user(db_session, email):
    user = User(
        email=email,
        hashed_password=hash_password("TestPassword123"),
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


def create_document(db_session, user_id, document_id):
    document = Document(
        document_id=document_id,
        filename="test.pdf",
        total_chunks=3,
        total_characters=1000,
        user_id=user_id,
    )
    db_session.add(document)
    db_session.commit()
    db_session.refresh(document)
    return document


def create_headers(user_id):
    token = create_access_token(data={"sub": str(user_id)})
    return {"Authorization": f"Bearer {token}"}


def test_user_can_access_own_documents(client, db_session, test_user):
    create_document(db_session, test_user.id, "user-one-doc")

    response = client.get(
        "/documents",
        headers=create_headers(test_user.id),
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["document_id"] == "user-one-doc"


def test_user_cannot_see_another_users_documents(
    client, db_session, test_user
):
    another_user = create_user(db_session, "another@example.com")
    create_document(db_session, another_user.id, "another-user-doc")

    response = client.get(
        "/documents",
        headers=create_headers(test_user.id),
    )

    assert response.status_code == 200
    assert response.json() == []


def test_user_can_access_own_document(
    client, db_session, test_user
):
    create_document(db_session, test_user.id, "my-document")

    response = client.get(
        "/document/my-document",
        headers=create_headers(test_user.id),
    )

    assert response.status_code == 200
    assert response.json()["document_id"] == "my-document"


def test_user_cannot_access_another_users_document(
    client, db_session, test_user
):
    another_user = create_user(db_session, "another@example.com")
    create_document(db_session, another_user.id, "private-document")

    response = client.get(
        "/document/private-document",
        headers=create_headers(test_user.id),
    )

    assert response.status_code == 400


def test_unauthenticated_user_cannot_access_documents(
    client, db_session, test_user
):
    create_document(db_session, test_user.id, "protected-document")

    response = client.get("/documents")

    assert response.status_code == 401


def test_user_can_create_chat_session_for_own_document(
    client, db_session, test_user
):
    create_document(db_session, test_user.id, "my-chat-document")

    response = client.post(
        "/chat-sessions",
        headers=create_headers(test_user.id),
        json={"document_id": "my-chat-document"},
    )

    assert response.status_code == 200
    assert response.json()["document_id"] == "my-chat-document"
    assert response.json()["title"] == "New Chat"
    assert "session_id" in response.json()


def test_user_cannot_create_chat_session_for_another_users_document(
    client, db_session, test_user
):
    another_user = create_user(db_session, "another@example.com")
    create_document(db_session, another_user.id, "private-chat-document")

    response = client.post(
        "/chat-sessions",
        headers=create_headers(test_user.id),
        json={"document_id": "private-chat-document"},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Document not found"


def test_user_cannot_access_another_users_chat_session(
    client, db_session, test_user
):
    another_user = create_user(db_session, "another@example.com")
    create_document(db_session, another_user.id, "another-chat-document")

    session = ChatSession(
        session_id=str(uuid.uuid4()),
        document_id="another-chat-document",
        title="Private chat",
    )
    db_session.add(session)
    db_session.commit()

    response = client.get(
        f"/chat-sessions/{session.session_id}/messages",
        headers=create_headers(test_user.id),
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Chat session not found"
