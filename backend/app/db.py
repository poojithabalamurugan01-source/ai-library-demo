"""Database connection. SQLite locally, Azure SQL in the cloud: the only
difference is the DATABASE_URL environment variable."""

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from sqlalchemy.pool import StaticPool

from app.config import settings


class Base(DeclarativeBase):
    pass


def make_engine(url: str) -> Engine:
    is_sqlite = url.startswith("sqlite")
    # SQLite needs this to be used from FastAPI's worker threads.
    options = {"connect_args": {"check_same_thread": False}} if is_sqlite else {}
    if url in ("sqlite://", "sqlite:///:memory:"):
        # An in-memory database lives in one connection, so share that one (used by tests).
        options["poolclass"] = StaticPool
    if not is_sqlite:
        # Azure SQL's free tier sleeps when idle and drops old connections:
        # test each connection before use and refresh them every half hour.
        options.update(pool_pre_ping=True, pool_recycle=1800)
    engine = create_engine(url, **options)
    if is_sqlite:
        # SQLite ignores foreign keys unless asked. Azure SQL always enforces them.
        @event.listens_for(engine, "connect")
        def _enforce_foreign_keys(connection, _record):
            cursor = connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    return engine


engine = make_engine(settings.database_url)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


def get_db():
    """FastAPI dependency: one database session per request."""
    with SessionLocal() as session:
        yield session
