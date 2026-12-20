"""SQLAlchemy 2.0 database setup (SQLite initially, PostgreSQL-ready)."""

import os

os.environ.setdefault("DISABLE_SQLALCHEMY_CEXT", "1")

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import get_settings

settings = get_settings()

connect_args = {}
if settings.database_url.startswith("sqlite"):
    connect_args = {"check_same_thread": False, "timeout": 30}

engine = create_engine(
    settings.database_url,
    connect_args=connect_args,
    pool_pre_ping=True,
)

if settings.database_url.startswith("sqlite"):
    from sqlalchemy import event

    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA journal_mode=WAL;")
        cursor.execute("PRAGMA busy_timeout=30000;")
        cursor.close()

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    # Import models so metadata is populated before create_all
    from sqlalchemy import inspect, text
    from app import models  # noqa: F401

    Base.metadata.create_all(bind=engine)

    # Lightweight additive column check for existing SQLite databases
    if settings.database_url.startswith("sqlite"):
        inspector = inspect(engine)
        with engine.begin() as conn:
            lesson_cols = {c["name"] for c in inspector.get_columns("lessons")}
            if "video_language" not in lesson_cols:
                conn.execute(text("ALTER TABLE lessons ADD COLUMN video_language VARCHAR(16) DEFAULT 'en'"))
            if "source_notes_text" not in lesson_cols:
                conn.execute(text("ALTER TABLE lessons ADD COLUMN source_notes_text TEXT DEFAULT ''"))
            job_cols = {c["name"] for c in inspector.get_columns("pipeline_jobs")}
            if "language" not in job_cols:
                conn.execute(text("ALTER TABLE pipeline_jobs ADD COLUMN language VARCHAR(16) DEFAULT 'en'"))
