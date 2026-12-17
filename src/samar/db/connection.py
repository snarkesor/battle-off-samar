"""
Database connection and session management.

Reads DATABASE_URL from the environment. Supports both SQLite (local dev)
and PostgreSQL+PostGIS (production via Supabase).
"""

import os

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///./samar_dev.db")

# SQLite requires check_same_thread=False for Streamlit's threaded model
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(DATABASE_URL, connect_args=connect_args, echo=False)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def get_db():
    """Yield a database session and ensure it is closed on exit."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
