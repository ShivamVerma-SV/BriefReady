import os
import ssl
from collections.abc import Generator
from typing import Any

from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.pool import NullPool

from app.core.config import Settings, get_settings


class Base(DeclarativeBase):
    pass


def should_use_ssl(settings: Settings) -> bool:
    """Enable TLS for PyMySQL when explicitly requested or connecting to TiDB Cloud."""
    if settings.database_url.startswith("sqlite"):
        return False
    if settings.database_ssl is not None:
        return settings.database_ssl
    url_lower = settings.database_url.lower()
    return "tidbcloud.com" in url_lower or "ssl=true" in url_lower


def build_connect_args(settings: Settings) -> dict[str, Any]:
    if settings.database_url.startswith("sqlite"):
        return {"check_same_thread": False}
    if should_use_ssl(settings):
        try:
            import certifi

            ssl_ctx = ssl.create_default_context(cafile=certifi.where())
        except ImportError:
            ssl_ctx = ssl.create_default_context()
        return {"ssl": ssl_ctx}
    return {}


def _build_engine():
    settings = get_settings()
    connect_args = build_connect_args(settings)
    kwargs: dict[str, Any] = {
        "future": True,
    }
    if settings.database_url.startswith("sqlite"):
        pass
    elif os.getenv("VERCEL"):
        # Serverless functions should not hold persistent idle pool connections.
        kwargs["poolclass"] = NullPool
    else:
        kwargs["pool_pre_ping"] = True
        kwargs["pool_recycle"] = 280
        kwargs["pool_size"] = 5
        kwargs["max_overflow"] = 10

    return create_engine(settings.database_url, connect_args=connect_args, **kwargs)


engine = _build_engine()
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, class_=Session)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_db_connection(db: Session) -> bool:
    try:
        db.execute(text("SELECT 1"))
        return True
    except Exception:
        return False
