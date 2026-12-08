import os
import threading
from collections.abc import Generator
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings


def _resolve_database_url() -> str:
    settings = get_settings()
    raw = (
        os.environ.get("DATABASE_URL")
        or os.environ.get("POSTGRES_URL")
        or os.environ.get("DATABASE_URL_POOLED")
        or settings.database_url
    )
    if raw.startswith("postgres://"):
        raw = "postgresql+psycopg://" + raw[len("postgres://") :]
    elif raw.startswith("postgresql://") and "+psycopg" not in raw:
        raw = "postgresql+psycopg://" + raw[len("postgresql://") :]

    # On Vercel serverless without a configured Postgres URL, local workspace is read-only;
    # fall back cleanly to writable /tmp SQLite rather than crashing on startup.
    if os.environ.get("VERCEL") and raw.startswith("sqlite:///./"):
        return "sqlite:////tmp/capf_commander.db"
    return raw


DATABASE_URL = _resolve_database_url()
is_sqlite = DATABASE_URL.startswith("sqlite")

connect_args = {"check_same_thread": False} if is_sqlite else {}
engine_kwargs: dict = {"connect_args": connect_args, "echo": False, "future": True}
if not is_sqlite:
    engine_kwargs["pool_pre_ping"] = True
    engine_kwargs["pool_recycle"] = 300

engine = create_engine(DATABASE_URL, **engine_kwargs)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, class_=Session)


class Base(DeclarativeBase):
    pass


_init_lock = threading.Lock()
_initialized = False


def ensure_tables_created() -> None:
    global _initialized
    if _initialized:
        return
    with _init_lock:
        if _initialized:
            return
        from app.models import models  # noqa: F401
        Base.metadata.create_all(bind=engine)
        _initialized = True


def get_db() -> Generator[Session, None, None]:
    ensure_tables_created()
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
