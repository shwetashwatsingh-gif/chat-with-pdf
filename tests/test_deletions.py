
from database.models import Document, ChatSession, Message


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


def create_chat_session(db_session, document_id, session_id):
    session = ChatSession(
        session_id=session_id,
        document_id=document_id,
        title="Test Chat",
    )
    db_session.add(session)
    db_session.commit()
    db_session.refresh(session)
    return session


def create_headers(user_id):
    from services.token_service import create_access_token

    token = create_access_token(data={"sub": str(user_id)})
    return {"Authorization": f"Bearer {token}"}


def test_user_can_delete_own_document(
    client, db_session, test_user
):
    create_document(db_session, test_user.id, "delete-my-document")

    response = client.delete(
        "/documents/delete-my-document",
        headers=create_headers(test_user.id),
    )

    assert response.status_code == 200
    assert response.json()["message"] == (
        "Document and associated data deleted successfully"
    )

    document = db_session.query(Document).filter(
        Document.document_id == "delete-my-document"
    ).first()

    assert document is None


def test_user_cannot_delete_another_users_document(
    client, db_session, test_user
):
    from database.models import User
    from services.auth_service import hash_password

    another_user = User(
        email="another-delete@example.com",
        hashed_password=hash_password("TestPassword123"),
    )
    db_session.add(another_user)
    db_session.commit()
    db_session.refresh(another_user)

    create_document(
        db_session,
        another_user.id,
        "private-delete-document",
    )

    response = client.delete(
        "/documents/private-delete-document",
        headers=create_headers(test_user.id),
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Document not found"

    document = db_session.query(Document).filter(
        Document.document_id == "private-delete-document"
    ).first()

    assert document is not None


def test_user_can_delete_own_chat_session(
    client, db_session, test_user
):
    create_document(db_session, test_user.id, "my-chat-document")

    create_chat_session(
        db_session,
        "my-chat-document",
        "my-test-session",
    )

    db_session.add(
        Message(
            session_id="my-test-session",
            role="user",
            content="Hello",
        )
    )
    db_session.commit()

    response = client.delete(
        "/chat-sessions/my-test-session",
        headers=create_headers(test_user.id),
    )

    assert response.status_code == 200
    assert response.json()["message"] == (
        "Chat session deleted successfully"
    )

    session = db_session.query(ChatSession).filter(
        ChatSession.session_id == "my-test-session"
    ).first()

    assert session is None

    messages = db_session.query(Message).filter(
        Message.session_id == "my-test-session"
    ).all()

    assert messages == []


def test_user_cannot_delete_another_users_chat_session(
    client, db_session, test_user
):
    from database.models import User
    from services.auth_service import hash_password

    another_user = User(
        email="another-session@example.com",
        hashed_password=hash_password("TestPassword123"),
    )
    db_session.add(another_user)
    db_session.commit()
    db_session.refresh(another_user)

    create_document(
        db_session,
        another_user.id,
        "private-session-document",
    )

    create_chat_session(
        db_session,
        "private-session-document",
        "private-test-session",
    )

    response = client.delete(
        "/chat-sessions/private-test-session",
        headers=create_headers(test_user.id),
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Chat session not found"

    session = db_session.query(ChatSession).filter(
        ChatSession.session_id == "private-test-session"
    ).first()

    assert session is not None


def test_document_is_preserved_when_chroma_deletion_fails(
    client, db_session, test_user, monkeypatch
):
    from database.models import Document
    import main

    create_document(
        db_session,
        test_user.id,
        "chroma-failure-document"
    )

    def mock_delete_embeddings(document_id):
        raise Exception("ChromaDB unavailable")

    monkeypatch.setattr(
        main,
        "delete_document_embeddings",
        mock_delete_embeddings
    )

    response = client.delete(
        "/documents/chroma-failure-document",
        headers=create_headers(test_user.id)
    )

    assert response.status_code == 503

    document = db_session.query(Document).filter(
        Document.document_id == "chroma-failure-document"
    ).first()

    assert document is not None