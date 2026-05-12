"""
Shared test configuration for lang-learn-backend.
Uses an in-memory SQLite database to isolate tests from production data.
"""
import os
import pytest

# Must be set BEFORE importing app modules to override the DATABASE_URL
os.environ["DATABASE_URL"] = "sqlite:///./test_temp.db"

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from fastapi.testclient import TestClient

from app.database import Base, get_db
from app.main import app

engine = create_engine(
    "sqlite:///./test_temp.db",
    connect_args={"check_same_thread": False}
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
# Drop and recreate all tables to ensure a clean slate each test run
Base.metadata.drop_all(bind=engine)
Base.metadata.create_all(bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(scope="session", autouse=True)
def seed_test_db():
    """Seed courses/lessons and sentences into the test DB once per session."""
    from app.services.seed import seed_lessons
    from app.migrations.add_sentence_srs import seed_sentences
    db = TestingSessionLocal()
    try:
        seed_lessons(db)
        seed_sentences(db)
    finally:
        db.close()


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="session")
def auth_headers(client):
    """Register a test user and return Authorization headers."""
    client.post("/api/v1/auth/register", json={"username": "testuser", "password": "testpass123"})
    resp = client.post(
        "/api/v1/auth/login",
        data={"username": "testuser", "password": "testpass123"}
    )
    token = resp.json()["data"]["access_token"]
    return {"Authorization": f"Bearer {token}"}
