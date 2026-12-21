"""
Pytest configuration for the LeadIQ Python service.

Creates an isolated SQLite test database (`test.db`), overrides the
`get_db` dependency to use it, and provides a FastAPI TestClient fixture.
"""

import os
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base, get_db
from app.main import app

# Remove any stale test database before configuring.
TEST_DB_PATH = os.path.join(os.path.dirname(__file__), "test.db")
if os.path.exists(TEST_DB_PATH):
    os.remove(TEST_DB_PATH)

SQLALCHEMY_DATABASE_URL = f"sqlite:///{TEST_DB_PATH}"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
)
TestingSessionLocal = sessionmaker(
    autocommit=False, autoflush=False, bind=engine
)

# Create all tables in the test database.
Base.metadata.create_all(bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(scope="function")
def client():
    """FastAPI TestClient backed by the isolated test database."""
    return TestClient(app)


@pytest.fixture(scope="function", autouse=True)
def clean_db():
    """Clear all tables after each test so tests are isolated."""
    yield
    # Delete all rows from all tables in reverse dependency order.
    db = TestingSessionLocal()
    try:
        for table in reversed(Base.metadata.sorted_tables):
            db.execute(table.delete())
        db.commit()
    finally:
        db.close()


@pytest.fixture(scope="function")
def db_session():
    """Raw SQLAlchemy session bound to the test database."""
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
