import os


from sqlalchemy import create_engine, URL
from sqlalchemy.orm import sessionmaker, declarative_base

from core.config import (
    MYSQL_HOST,
    MYSQL_PORT,
    MYSQL_USER,
    MYSQL_PASSWORD,
    MYSQL_DATABASE
)

# 1. Create database URL safely
DATABASE_URL = URL.create(
    drivername="mysql+pymysql",
    username=MYSQL_USER,
    password=MYSQL_PASSWORD,
    host=MYSQL_HOST,
    port=MYSQL_PORT,
    database=MYSQL_DATABASE
)

# 2. Create database engine
engine = create_engine(
    DATABASE_URL,
    echo=os.getenv("SQL_ECHO", "false").lower() == "true"
)

# 3. Create database session
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

# 4. Create base class for database models
Base = declarative_base()

# 5. Database dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
