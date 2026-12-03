
import main

from database.models import Document, ChatSession, Message
from services.token_service import create_access_token


# Helper: Generate JWT authentication headers
def create_headers(user_id):
    token = create_access_token(data={"sub": str(user_id)})
    return {"Authorization": f"Bearer {token}"}


# Helper: Create a document and chat session
def create_test_session(db_session, user_id):
    document = Document(
        document_id="chat-test-document",
        filename="test.pdf",
        total_chunks=3,
        total_characters=1000,
        user_id=user_id,
    )

    db_session.add(document)

    session = ChatSession(
        session_id="chat-test-session",
        document_id="chat-test-document",
        title="Test Chat",
    )

    db_session.add(session)
    db_session.commit()

    return session


# TEST 1: User can successfully send a chat message
def test_user_can_send_chat_message(
    client, db_session, test_user, monkeypatch
):
    create_test_session(db_session, test_user.id)

    def mock_rag_answer(question, documents_id):
        return {
            "answer": "FastAPI is a Python web framework.",
            "sources": ["chunk_1"],
        }

    monkeypatch.setattr(
        main,
        "generate_rag_answer",
        mock_rag_answer,
    )

    response = client.post(
        "/chat-session/chat-test-session/messages",
        json={"question": "What is FastAPI?"},
        headers=create_headers(test_user.id),
    )

    assert response.status_code == 200

    assert response.json()["answer"] == (
        "FastAPI is a Python web framework."
    )

    assert response.json()["sources"] == ["chunk_1"]

    messages = (
        db_session.query(Message)
        .filter(Message.session_id == "chat-test-session")
        .order_by(Message.id.asc())
        .all()
    )

    assert len(messages) == 2

    assert messages[0].role == "user"
    assert messages[0].content == "What is FastAPI?"

    assert messages[1].role == "assistant"
    assert messages[1].content == (
        "FastAPI is a Python web framework."
    )


# TEST 2: User cannot access another user's chat session
def test_user_cannot_chat_with_another_users_session(
    client, db_session, test_user, monkeypatch
):
    from database.models import User
    from services.auth_service import hash_password

    another_user = User(
        email="another-chat@example.com",
        hashed_password=hash_password("TestPassword123"),
    )

    db_session.add(another_user)
    db_session.commit()
    db_session.refresh(another_user)

    create_test_session(db_session, another_user.id)

    def mock_rag_answer(question, documents_id):
        raise AssertionError("RAG should not be called")

    monkeypatch.setattr(
        main,
        "generate_rag_answer",
        mock_rag_answer,
    )

    response = client.post(
        "/chat-session/chat-test-session/messages",
        json={"question": "What is in this document?"},
        headers=create_headers(test_user.id),
    )

    assert response.status_code == 404

    assert response.json()["detail"] == (
        "Chat session not found"
    )


# TEST 3: RAG failure returns HTTP 502
def test_chat_returns_502_when_rag_fails(
    client, db_session, test_user, monkeypatch
):
    create_test_session(db_session, test_user.id)

    def mock_rag_answer(question, documents_id):
        raise Exception("Gemini API unavailable")

    monkeypatch.setattr(
        main,
        "generate_rag_answer",
        mock_rag_answer,
    )

    response = client.post(
        "/chat-session/chat-test-session/messages",
        json={"question": "Explain FastAPI"},
        headers=create_headers(test_user.id),
    )

    assert response.status_code == 502

    assert response.json()["detail"] == (
        "Unable to generate an answer. Please try again."
    )

    messages = db_session.query(Message).filter(
        Message.session_id == "chat-test-session"
    ).all()

    assert messages == []


# TEST 4: Empty AI response returns HTTP 502
def test_chat_returns_502_when_rag_answer_is_empty(
    client, db_session, test_user, monkeypatch
):
    create_test_session(db_session, test_user.id)

    def mock_rag_answer(question, documents_id):
        return {
            "answer": "",
            "sources": [],
        }

    monkeypatch.setattr(
        main,
        "generate_rag_answer",
        mock_rag_answer,
    )

    response = client.post(
        "/chat-session/chat-test-session/messages",
        json={"question": "Explain FastAPI"},
        headers=create_headers(test_user.id),
    )

    assert response.status_code == 502

    messages = db_session.query(Message).filter(
        Message.session_id == "chat-test-session"
    ).all()

    assert messages == []
