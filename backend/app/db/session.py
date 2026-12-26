"""Database engine, session factory, and FastAPI session dependency."""

import logging
from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings
from app.db.base import Base

logger = logging.getLogger(__name__)

_engine = None
_SessionLocal = None


def get_engine():
    """Lazily initialize the SQLAlchemy engine from configured DATABASE_URL."""
    global _engine
    if _engine is None:
        settings = get_settings()
        connect_args = (
            {"check_same_thread": False}
            if settings.database_url.startswith("sqlite")
            else {}
        )
        _engine = create_engine(
            settings.database_url,
            pool_pre_ping=True,
            connect_args=connect_args,
        )
    return _engine


def get_session_factory():
    """Return a cached sessionmaker bound to the active engine."""
    global _SessionLocal
    if _SessionLocal is None:
        _SessionLocal = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=get_engine(),
        )
    return _SessionLocal


def init_db() -> None:
    """Create database tables if they do not exist yet."""
    # Import models so SQLAlchemy registers metadata before create_all.
    from app.db import models  # noqa: F401

    Base.metadata.create_all(bind=get_engine())
    logger.info("Database schema verified")


def get_db() -> Generator[Session, None, None]:
    """Yield a scoped database session per HTTP request."""
    session = get_session_factory()()
    try:
        yield session
    finally:
        session.close()
