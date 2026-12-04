
from fastapi import FastAPI,UploadFile,File,HTTPException,Depends
from fastapi.middleware.cors import CORSMiddleware
from services.pdf_service import extract_pdf_reader
from services.chunk_service import split_text_into_chunks
from services.embedding_service import generate_embeddings
from  services.vector_service import store_embeddings
from uuid import uuid4
from database.mysql import Base, engine, get_db
from database import models
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from database.models import Document, User, ChatSession, Message


from services.rag_service import generate_rag_answer
import uuid
import logging

from sqlalchemy.exc import SQLAlchemyError
from routers.auth import router as auth_router
from core.dependencies import get_current_user

from services.vector_service import delete_document_embeddings
from core.config import CORS_ORIGINS, MAX_DOCUMENTS_PER_USER
from core.limiter import limiter
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from fastapi import Request
logger = logging.getLogger(__name__)
# Base.metadata contains the registered SQLAlchemy models.

Base.metadata.create_all(bind=engine)


class ChatSessionCreate(BaseModel):
    document_id: str = Field(
        min_length=1,
        max_length=100
    )


class ChatMessageCreate(BaseModel):
    question: str = Field(
        min_length=1,
        max_length=5000
    )


app = FastAPI()
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)

@app.get("/")
def home():
    return {"message": "Chat with PDF API is running"}



@app.post("/upload-file")
@limiter.limit("10/hour")
def upload_pdf(
    request: Request,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB

    document_count = db.query(Document).filter(
        Document.user_id == current_user.id
    ).count()

    if document_count >= MAX_DOCUMENTS_PER_USER:
        raise HTTPException(
            status_code=403,
            detail=f"Document limit reached ({MAX_DOCUMENTS_PER_USER}). Delete a document to upload another."
        )

    # Step 1: Validate filename
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are allowed"
        )

    try:
        # Step 2: Check file size
        file_content = file.file.read(MAX_FILE_SIZE + 1)

        if not file_content:
            raise HTTPException(
                status_code=400,
                detail="Uploaded file is empty"
            )

        if len(file_content) > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=413,
                detail="File size cannot exceed 10 MB"
            )

        # Step 3: Validate PDF signature
        if not file_content.startswith(b"%PDF-"):
            raise HTTPException(
                status_code=400,
                detail="Invalid PDF file"
            )

        # Reset file pointer
        file.file.seek(0)

        # Step 4: Extract PDF text
        extracted_text = extract_pdf_reader(file.file)

        if not extracted_text.strip():
            raise HTTPException(
                status_code=422,
                detail="No extractable text found in PDF"
            )

        # Step 5: Split text into chunks
        chunks = split_text_into_chunks(extracted_text)

        document_id = str(uuid4())

        # Step 6: Generate embeddings
        embeddings = generate_embeddings(chunks)

        # Step 7: Store embeddings in ChromaDB
        storage_result = store_embeddings(
            chunks=chunks,
            embeddings=embeddings,
            document_id=document_id,
            filename=file.filename
        )

        # Step 8: Save document in MySQL
        document = Document(
            document_id=document_id,
            filename=file.filename,
            total_chunks=len(chunks),
            total_characters=len(extracted_text),
            user_id=current_user.id
        )

        db.add(document)
        db.commit()
        db.refresh(document)

        return {
            "status": "success",
            "filename": file.filename,
            "message":"Pdf uploaded and processed successfully",
            "document": {
            "document_id": document_id,
            "filename": file.filename,
            "total_characters": len(extracted_text),
            "total_chunks": len(chunks),
            "collection_name": storage_result["collection_name"]
    }
        }

    except HTTPException:
        raise

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to process PDF"
        )

    finally:
        file.file.close()







@app.get("/documents")
def get_documents(db:Session= Depends(get_db),current_user: User= Depends(get_current_user)):
    documents=db.query(Document).filter(Document.user_id == current_user.id).all()
    return documents

@app.get("/document/{document_id}")
def get_documents(document_id:str, db:Session=Depends(get_db),current_user :User = Depends(get_current_user )):
    document=db.query(Document).filter(Document.document_id == document_id,Document.user_id == current_user.id).first()

    if not document:
        raise HTTPException(
            status_code=400,
            detail="Document Not found"
        )
    return document





@app.post("/chat-sessions")
def create_chat_sessions(request:ChatSessionCreate,db:Session=Depends(get_db),current_user:User= Depends(get_current_user)):
    document=db.query(Document).filter(Document.document_id == request.document_id,Document.user_id==current_user.id).first()
    if not document:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )
    session_id=str(uuid.uuid4())
    new_session = ChatSession(
        session_id=session_id,
        document_id=request.document_id,
        title="New Chat"
    )

    # Step 4: Save session in MySQL
    db.add(new_session)
    db.commit()
    db.refresh(new_session)

    # Step 5: Return session details
    return {
        "session_id": new_session.session_id,
        "document_id": new_session.document_id,
        "title": new_session.title,
        "created_at": new_session.created_at
    }



@app.post("/chat-session/{session_id}/messages")
@limiter.limit("30/minute")
def create_chat_message(
    request: Request,
    session_id: str,
    payload: ChatMessageCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # 1. Verify that the session belongs to the current user.
    try:
        chat_session = (
            db.query(ChatSession)
            .join(
                Document,
                ChatSession.document_id == Document.document_id
            )
            .filter(
                ChatSession.session_id == session_id,
                Document.user_id == current_user.id
            )
            .first()
        )

    except SQLAlchemyError:
        db.rollback()
        logger.exception("Database error while finding chat session")
        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve chat session"
        )

    if not chat_session:
        raise HTTPException(
            status_code=404,
            detail="Chat session not found"
        )

    # 2. Generate the answer using the RAG pipeline.
    # Do this before saving either message.
    try:
        rag_result = generate_rag_answer(
            question=payload.question,
            documents_id=chat_session.document_id
        )

        answer = rag_result.get("answer")
        sources = rag_result.get("sources", [])

        if not isinstance(answer, str) or not answer.strip():
            raise ValueError("RAG pipeline returned an empty answer")

        if not isinstance(sources, list):
            raise ValueError("RAG pipeline returned invalid sources")

    except Exception:
        logger.exception("RAG pipeline failed for session %s", session_id)
        raise HTTPException(
            status_code=502,
            detail="Unable to generate an answer. Please try again."
        )

    # 3. Save both messages in one database transaction.
    try:
        user_message = Message(
            session_id=chat_session.session_id,
            role="user",
            content=payload.question
        )

        assistant_message = Message(
            session_id=chat_session.session_id,
            role="assistant",
            content=answer
        )

        db.add_all([user_message, assistant_message])
        db.commit()

    except SQLAlchemyError:
        db.rollback()
        logger.exception("Database error while saving chat messages")
        raise HTTPException(
            status_code=500,
            detail="Unable to save chat messages"
        )

    # 4. Return the response only after the transaction succeeds.
    return {
        "session_id": chat_session.session_id,
        "document_id": chat_session.document_id,
        "question": payload.question,
        "answer": answer,
        "sources": sources
    }


@app.get("/chat-sessions/{session_id}/messages")
def get_chat_messages(
    session_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Step 1: Check session ownership
    chat_session = db.query(ChatSession).join(Document,ChatSession.document_id == Document.document_id).filter(ChatSession.session_id == session_id,Document.user_id == current_user.id).first()

    if not chat_session:
        raise HTTPException(
            status_code=404,
            detail="Chat session not found"
        )

    # Step 2: Get all messages
    messages = db.query(Message).filter(
        Message.session_id == session_id
    ).order_by(Message.id.asc()).all()

    # Step 3: Return conversation history
    return {
        "session_id": session_id,
        "messages": [
            {
                "role": message.role,
                "content": message.content,
                "created_at": message.created_at
            }
            for message in messages
        ]
    }




@app.get("/documents/{document_id}/chat-sessions")
def get_document_chat_sessions(
    document_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Step 1: Check document ownership
    document = db.query(Document).filter(
        Document.document_id == document_id,
        Document.user_id == current_user.id
    ).first()

    if not document:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    # Step 2: Get all chat sessions for this document
    chat_sessions = db.query(ChatSession).filter(
        ChatSession.document_id == document_id
    ).order_by(ChatSession.id.desc()).all()

    # Step 3: Return chat sessions
    return {
        "document_id": document_id,
        "filename": document.filename,
        "total_sessions": len(chat_sessions),
        "sessions": [
            {
                "session_id": chat_session.session_id,
                "title": chat_session.title,
                "created_at": chat_session.created_at
            }
            for chat_session in chat_sessions
        ]
    }



@app.delete("/documents/{document_id}")
def delete_document(
    document_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Step 1: Verify document ownership
    document = db.query(Document).filter(
        Document.document_id == document_id,
        Document.user_id == current_user.id
    ).first()

    if not document:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    try:
        # Step 2: Delete vectors from ChromaDB first
        try:
            delete_document_embeddings(document_id)
        except Exception:
            raise HTTPException(
                status_code=503,
                detail="Unable to delete document vectors. Please try again."
            )

        # Step 3: Get associated chat sessions
        chat_sessions = db.query(ChatSession).filter(
            ChatSession.document_id == document_id
        ).all()

        session_ids = [
            session.session_id for session in chat_sessions
        ]

        # Step 4: Delete associated messages
        if session_ids:
            db.query(Message).filter(
                Message.session_id.in_(session_ids)
            ).delete(synchronize_session=False)

        # Step 5: Delete chat sessions
        db.query(ChatSession).filter(
            ChatSession.document_id == document_id
        ).delete(synchronize_session=False)

        # Step 6: Delete document
        db.delete(document)
        db.commit()

        return {
            "message": "Document and associated data deleted successfully",
            "document_id": document_id
        }

    except HTTPException:
        db.rollback()
        raise

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to delete document"
        )


@app.delete("/chat-sessions/{session_id}")
def delete_chat_session(
    session_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Step 1: Find session and verify ownership
    chat_session = db.query(ChatSession).join(
        Document,
        ChatSession.document_id == Document.document_id
    ).filter(
        ChatSession.session_id == session_id,
        Document.user_id == current_user.id
    ).first()

    if not chat_session:
        raise HTTPException(
            status_code=404,
            detail="Chat session not found"
        )

    try:
        # Step 2: Delete chat session
        # Associated messages are deleted automatically
        # because of cascade="all,delete-orphan"
        db.delete(chat_session)
        db.commit()

        return {
            "message": "Chat session deleted successfully",
            "session_id": session_id
        }

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to delete chat session"
        )
