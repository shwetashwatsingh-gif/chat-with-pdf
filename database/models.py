from sqlalchemy import Column,Integer,String,DateTime,ForeignKey,Text
from database.mysql import Base
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship


class Document(Base):
    __tablename__="documents"
    id=Column(Integer,primary_key=True,index=True)
    document_id = Column(String(100), nullable=False, index=True, unique=True)
    filename=Column(String(255),nullable=False)
    total_chunks=Column(Integer,nullable=False)
    total_characters=Column(Integer,nullable=False)
    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )
    user_id = Column(
    Integer,
    ForeignKey("users.id"),
    nullable=True,
    index=True
    )
    


    






class ChatSession(Base):
    __tablename__="chat_sessions"
    id=Column(Integer,primary_key=True,index=True)
    session_id=Column(String(100),unique=True,nullable=False,index=True)
    document_id=Column(String(100),ForeignKey("documents.document_id"),nullable=False)
    title=Column(String(225),nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    messages=relationship("Message",back_populates="chat_session",cascade="all,delete-orphan")
    document = relationship("Document")



class Message(Base):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, index=True)

    session_id = Column(
        String(100),
        ForeignKey("chat_sessions.session_id"),
        nullable=False,
        index=True
    )

    role = Column(String(20), nullable=False)

    content = Column(Text, nullable=False)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    chat_session = relationship(
        "ChatSession",
        back_populates="messages"
    )



class User(Base):
    __tablename__="users"
    id=Column(Integer,primary_key=True,index=True)
    email=Column(String(255),unique=True,index=True,nullable=False)
    hashed_password=Column(String(255),nullable=False)
    created_at=Column(DateTime(timezone=True),server_default=func.now())

class VectorCleanup(Base):
    __tablename__ = "vector_cleanup"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    document_id = Column(
        String(100),
        nullable=False,
        unique=True,
        index=True
    )

    attempts = Column(
        Integer,
        nullable=False,
        default=0,
        server_default="0"
    )

    last_error = Column(
        Text,
        nullable=True
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )

class RevokedToken(Base):
    """Access tokens invalidated by logout, kept until they would expire anyway."""
    __tablename__ = "revoked_tokens"

    id = Column(Integer, primary_key=True, index=True)
    jti = Column(String(64), nullable=False, unique=True, index=True)
    expires_at = Column(DateTime(timezone=True), nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
