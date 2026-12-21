"""
Database configuration for the LeadIQ Python service.

Uses SQLAlchemy with SQLite. Foreign key constraints are enabled via
PRAGMA foreign_keys=ON so that relational integrity is enforced at the
database level (not just the ORM level).
"""

import os
from typing import Generator

from sqlalchemy import create_engine, event, Engine
from sqlalchemy.orm import sessionmaker, declarative_base

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./leadiq_ops.db")

# SQLite requires check_same_thread=False when used with FastAPI/Starlette
# because requests may be handled on different threads.
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(
    DATABASE_URL,
    connect_args=connect_args,
    echo=False,
)

# Enable SQLite foreign key constraints on every new connection.
if DATABASE_URL.startswith("sqlite"):

    @event.listens_for(engine, "connect")
    def set_sqlite_pragma(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db() -> Generator:
    """
    FastAPI dependency that yields a SQLAlchemy Session and ensures it is
    closed after the request completes.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Create all tables defined on the SQLAlchemy Base metadata."""
    Base.metadata.create_all(bind=engine)
