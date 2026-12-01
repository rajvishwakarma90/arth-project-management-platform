"""
Database connection and session management.

  engine       -> the actual connection pool to the database
  SessionLocal -> a "factory" that creates a new session (a unit of work)
  get_db()     -> a FastAPI dependency: gives each request its own session
                  and ALWAYS closes it afterwards.
"""

from collections.abc import Generator

from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings

is_sqlite = settings.DATABASE_URL.startswith("sqlite")

# SQLite needs check_same_thread=False because FastAPI may use the
# connection from different threads. PostgreSQL does not need it.
connect_args = {"check_same_thread": False} if is_sqlite else {}

engine = create_engine(
    settings.DATABASE_URL,
    connect_args=connect_args,
    pool_pre_ping=True,  # test a connection before using it (avoids "stale connection" errors)
)

if is_sqlite:
    # SQLite ignores foreign keys unless we switch them on for every connection.
    # Without this, ON DELETE CASCADE would silently do nothing in SQLite.
    @event.listens_for(engine, "connect")
    def _enable_sqlite_foreign_keys(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def get_db() -> Generator[Session, None, None]:
    """
    Used in API routes like:  db: Session = Depends(get_db)

    `yield` hands the session to the route. When the request is finished
    (successfully or with an error) the `finally` block closes it.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
