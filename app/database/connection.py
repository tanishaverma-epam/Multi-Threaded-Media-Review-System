"""
Database connection and session management.

Uses SQLAlchemy 2.x style with `create_engine` and `sessionmaker`.
Every time you need to talk to the database you should call
`get_session()` to obtain a *new* session and close it when done.
This is especially important for multithreaded usage — never share
a session across threads.
"""

import logging
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, Session

from app.config.settings import settings

logger = logging.getLogger(__name__)

# Create the engine once; it is thread-safe by design.
engine = create_engine(
    settings.DATABASE_URL,
    echo=False,
    connect_args={"check_same_thread": False, "timeout": 30} if "sqlite" in settings.DATABASE_URL else {},
)

# Enable WAL mode and foreign keys for SQLite (better concurrency).
if "sqlite" in settings.DATABASE_URL:
    @event.listens_for(engine, "connect")
    def _set_sqlite_pragmas(dbapi_conn, connection_record):
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA journal_mode=WAL;")
        cursor.execute("PRAGMA foreign_keys=ON;")
        cursor.close()

# Session factory — call this to get a new session.
SessionFactory = sessionmaker(bind=engine, expire_on_commit=False)


def get_session() -> Session:
    """
    Return a brand-new SQLAlchemy session.

    Always close the session when you're done:
        session = get_session()
        try:
            ...
        finally:
            session.close()
    """
    return SessionFactory()


def init_db() -> None:
    """
    Create all tables defined by the ORM models.
    Safe to call multiple times — existing tables are not recreated.
    """
    from app.database.models import Base  # local import to avoid circular deps
    Base.metadata.create_all(bind=engine)
    logger.info("Database tables created (if they didn't already exist).")