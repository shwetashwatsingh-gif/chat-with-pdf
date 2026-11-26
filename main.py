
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

from sqlalchemy.orm import Session
from database.mysql import get_db

from database.models import Document,ChatSession,Message
from services.retrieval_service import search_similar_chunks
from services.embedding_service import generate_query_embedding

from services.llm_service import generate_answer

from services.rag_service import generate_rag_answer
from pydantic import BaseModel
import uuid

from services.rag_service import generate_rag_answer

from routers.auth import router as auth_router

# Base.metadata contains the registered SQLAlchemy models.
Base.metadata.create_all(bind=engine)


class ChatSessionCreate(BaseModel):
    document_id:str

class ChatMessageCreate(BaseModel):
    question: str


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
def upload_pdf(file:UploadFile= File(...),db:Session=Depends(get_db)):
    #Validate file Extension
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only pdf files allowed"
        )

    try:
        extracted_text=extract_pdf_reader(file.file)

        if not extracted_text.strip():
            raise HTTPException(
                status_code=422,
                detail="No extractable text found in pdf"
            )

        chunks=split_text_into_chunks(extracted_text)

        document_id=str(uuid4())

        embeddings=generate_embeddings(chunks)

        storage_result = store_embeddings(
            chunks=chunks,
            embeddings=embeddings,
            document_id=document_id,
            filename=file.filename
        )

        document=Document(
        document_id=document_id,
        filename=file.filename,
        total_chunks=len(chunks),
        total_characters=len(extracted_text)
        )
        db.add(document)
        db.commit()
        db.refresh(document)
    
    #  4. Return extracted content
        return {
            "status":"success",
            "filename": file.filename,
            "document_id": document_id,
            "total_characters": len(extracted_text),
            "extracted_text": extracted_text,
            "chunks":chunks,
            "total_chunks":len(chunks),
            "collection_name":storage_result["collection_name"]
        }
    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unaable to process pdf"
        )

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
def get_documents(document_id:str, db:Session=Depends(get_db)):
    document=db.query(Document).filter(Document.document_id == document_id).first()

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
def create_chat_sessions(request:ChatSessionCreate,db:Session=Depends(get_db)):
    document=db.query(Document).filter(Document.document_id == request.document_id).first()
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

@app.post("/chat-session/{session_id/messages}")
def create_chat_message(session_id:str,request:ChatMessageCreate,db:Session= Depends(get_db)):
    chat_session=db.query(ChatSession).filter(ChatSession.session_id == session_id).first()
    if not chat_session:
        raise HTTPException(
            status_code=400,
            detail="Chat Session Not Found"
        )
    
    document=db.query(Document).filter(Document.document_id == chat_session.document_id).first()

    if not document:
            raise HTTPException(
                status_code=400,
                detail="Chat Session Not Found"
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
    db: Session = Depends(get_db)
):
    # Step 1: Check whether session exists
    chat_session = db.query(ChatSession).filter(
        ChatSession.session_id == session_id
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
    db: Session = Depends(get_db)
):
    # Step 1: Check whether document exists
    document = db.query(Document).filter(
        Document.document_id == document_id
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