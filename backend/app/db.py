"""Database engine / session setup (SQLite by default, Postgres-compatible)."""
from __future__ import annotations

from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from .config import BACKEND_DIR, get_settings


def _normalize_sqlite_url(url: str) -> str:
    """Make relative sqlite paths resolve under backend/data regardless of CWD."""
    prefix = "sqlite:///./"
    if url.startswith(prefix):
        rel = url[len(prefix):]
        abs_path = (BACKEND_DIR / rel).resolve()
        abs_path.parent.mkdir(parents=True, exist_ok=True)
        return f"sqlite:///{abs_path.as_posix()}"
    return url


_settings = get_settings()
DATABASE_URL = _normalize_sqlite_url(_settings.database_url)

_connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=_connect_args, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)


class Base(DeclarativeBase):
    pass


def get_db():
    """FastAPI dependency: yield a session, always close it."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Create tables if they don't exist."""
    from . import models  # noqa: F401  (ensure models are registered)

    Path(BACKEND_DIR / "data").mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(bind=engine)
