
from fastapi import FastAPI,UploadFile,File,HTTPException,Depends
from sqlalchemy import text
from services.pdf_service import extract_pdf_reader
from database.mysql import engine
from services.chunk_service import split_text_into_chunks
from services.embedding_service import generate_embeddings
from database.chroma import collection
from  services.vector_service import store_embeddings
from uuid import uuid4
from database.mysql import Base,engine
from database import models
from database.models import Document, User
from sqlalchemy.orm import Session
from database.mysql import get_db
from pydantic import BaseModel,Field
from database.models import Document,ChatSession,Message
from services.retrieval_service import search_similar_chunks
from services.embedding_service import generate_query_embedding

from services.llm_service import generate_answer

from services.rag_service import generate_rag_answer
from pydantic import BaseModel
import uuid

from services.rag_service import generate_rag_answer

from routers.auth import router as auth_router
from core.dependencies import get_current_user

from services.vector_service import delete_document_embeddings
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
app.include_router(auth_router)

@app.get("/")
def home():
    return {"message": "Chat with PDF API is running"}

@app.get("/test-db")
def test_db():
    try:
        with engine.connect() as connection:
            result = connection.execute(text("SELECT 1"))
            return {
                "status": "success",
                "database": "MySQL connected successfully",
                "result": result.scalar()
            }
    except Exception as e:
        return {
            "status": "error",
            "message": str(e)
        }


@app.post("/upload-file")
def upload_pdf(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB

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
            "document_id": document_id,
            "total_characters": len(extracted_text),
            "extracted_text": extracted_text,
            "chunks": chunks,
            "total_chunks": len(chunks),
            "collection_name": storage_result["collection_name"]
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



@app.get("/test-chunks")
def test_chunks():
    sample_text="This is a sample document" * 100

    chunks=split_text_into_chunks(
        text=sample_text,
        chunk_size=1000,
        chunk_overlap=200
    )
    return{
        "total chunks":len(chunks),
        "chunks":chunks
    }

@app.get("/embeddings")
def test_embeddings():
    sample_chunks=[
        "Python is a programming Language",
        "FastAPI is a Python framework.",
        "React is a JavaScript library."
    ]

    embeddings=generate_embeddings(sample_chunks)
    return {
        "total_embeddings": len(embeddings),
        "vector_dimensions": len(embeddings[0]),
        "first_embedding": embeddings[0][:5]
    }

@app.get("/chroma")
def test_chroma():
    return{
        "status":"success",
        "collection.name":collection.name,
        "total_documents": collection.count()

    }

@app.get("/verify-chroma")
def verify_chroma():

    results = collection.get(
        limit=5,
        include=["documents", "metadatas"]
    )

    return {
        "total_documents": collection.count(),
        "stored_ids": results["ids"],
        "stored_documents": results["documents"],
        "stored_metadata": results["metadatas"]
    }

@app.get("/documents")
def get_documents(db:Session= Depends(get_db)):
    documents=db.query(Document).all()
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

@app.get("/test-search")
def test_search(
    question: str,
    document_id:str
):
    query_embedding=generate_query_embedding(question)
    results=search_similar_chunks(
        query_embedding=query_embedding,
        document_id=document_id,
        top_k=3
    )
    return results


@app.get("/test-llm")
def test_llm():
    question = "What is the candidate's education?"

    context = """
    Master of Business Law, 2024-2026.
    Bachelor of Law, 2021-2024.
    Bachelor of Commerce, 2017-2020.
    """

    answer = generate_answer(
        question=question,
        context=context
    )

    return {
        "question": question,
        "answer": answer
    }

@app.get("/chat")
def chat_with_pdf(
    question:str,
    document_id:str
):
    result=generate_rag_answer(
        question=question,
        documents_id=document_id
    )
    return result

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
def create_chat_message(
    session_id: str,
    request: ChatMessageCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Step 1: Check session ownership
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

    # Step 2: Get associated document
    document = db.query(Document).filter(
        Document.document_id == chat_session.document_id,
        Document.user_id == current_user.id
    ).first()

    if not document:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    # Step 3: Generate answer using RAG
    rag_result = generate_rag_answer(
        question=request.question,
        documents_id=document.document_id
    )

    # Step 4: Save user's question
    user_message = Message(
        session_id=chat_session.session_id,
        role="user",
        content=request.question
    )

    db.add(user_message)

    # Step 5: Save AI's answer
    assistant_message = Message(
        session_id=chat_session.session_id,
        role="assistant",
        content=rag_result["answer"]
    )

    db.add(assistant_message)

    # Step 6: Commit messages to MySQL
    db.commit()

    return {
        "session_id": chat_session.session_id,
        "document_id": document.document_id,
        "question": request.question,
        "answer": rag_result["answer"],
        "sources": rag_result["sources"]
    }

@app.get("/chat-sessions/{session_id}/messages")
def get_chat_messages(
    session_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Step 1: Check session ownership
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

    # Step 2: Get all chat session IDs
    chat_sessions = db.query(ChatSession).filter(
        ChatSession.document_id == document_id
    ).all()

    session_ids = [
        session.session_id for session in chat_sessions
    ]

    try:
        # Step 3: Delete messages belonging to those sessions
        if session_ids:
            db.query(Message).filter(
                Message.session_id.in_(session_ids)
            ).delete(synchronize_session=False)

        # Step 4: Delete chat sessions
        db.query(ChatSession).filter(
            ChatSession.document_id == document_id
        ).delete(synchronize_session=False)

        # Step 5: Delete document from MySQL
        db.delete(document)
        db.commit()

        # Step 6: Delete document embeddings from ChromaDB
        delete_document_embeddings(document_id)

        return {
            "message": "Document and associated data deleted successfully",
            "document_id": document_id
        }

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
