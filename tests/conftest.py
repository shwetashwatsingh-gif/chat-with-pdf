
import os
from unittest.mock import MagicMock
import sys
import types

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

# Set test configuration before importing application modules.
os.environ["MYSQL_HOST"] = "localhost"
os.environ["MYSQL_PORT"] = "3306"
os.environ["MYSQL_USER"] = "test"
os.environ["MYSQL_PASSWORD"] = "test"
os.environ["MYSQL_DATABASE"] = "test_db"
os.environ["GEMINI_API_KEY"] = "test-api-key"
os.environ["JWT_SECRET_KEY"] = "test-secret-key-for-tests-only"
os.environ["JWT_ALGORITHM"] = "HS256"
os.environ["ACCESS_TOKEN_EXPIRE_MINUTES"] = "30"
os.environ["RATE_LIMIT_ENABLED"] = "false"

# Prevent the application from opening a real ChromaDB database.
fake_chroma = types.ModuleType("database.chroma")
fake_chroma.collection = MagicMock()
fake_chroma.collection.name = "test_collection"
sys.modules["database.chroma"] = fake_chroma

from database.mysql import Base, get_db
from database import models  # Register all SQLAlchemy models.

# main.py calls create_all() during import. Suppress that call so
# it cannot attempt to connect to the real MySQL database.
original_create_all = Base.metadata.create_all
Base.metadata.create_all = lambda *args, **kwargs: None

try:
    import main
finally:
    Base.metadata.create_all = original_create_all


TEST_DATABASE_URL = "sqlite://"

test_engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

TestingSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=test_engine,
)


@pytest.fixture
def db_session():
    Base.metadata.create_all(bind=test_engine)
    db = TestingSessionLocal()

    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=test_engine)


@pytest.fixture
def client(db_session):
    def override_get_db():
        yield db_session

    main.app.dependency_overrides[get_db] = override_get_db

    with TestClient(main.app) as test_client:
        yield test_client

    main.app.dependency_overrides.clear()


@pytest.fixture
def test_user(db_session):
    from database.models import User
    from services.auth_service import hash_password

    user = User(
        email="test@example.com",
        hashed_password=hash_password("TestPassword123"),
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    return user


@pytest.fixture
def auth_headers(test_user):
    from services.token_service import create_access_token

    token = create_access_token(
        data={"sub": str(test_user.id)}
    )

    return {
        "Authorization": f"Bearer {token}"
    }
