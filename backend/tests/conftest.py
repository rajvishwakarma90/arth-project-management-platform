"""
Shared test setup. pytest loads conftest.py automatically.

API TESTS need a database. We must NOT use the real dev.db, so:
  * every test gets a brand-new, EMPTY in-memory SQLite database
  * we swap the app's get_db with one that uses this test database
    ("dependency override")
So tests never affect each other or your real data.
"""

import os

# Must be set BEFORE the app (and its settings) are imported.
os.environ["BCRYPT_ROUNDS"] = "4"      # fast password hashing, tests only
os.environ["EMAIL_ENABLED"] = "false"  # never send real emails from tests
os.environ["DEADLINE_REMINDERS_ENABLED"] = "false"  # no background timer; tests call the job directly

import pytest  # noqa: E402  (imports after the env setup on purpose)
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import app.models  # noqa: F401  (registers all tables on Base.metadata)
from app.database.base import Base
from app.database.connection import get_db
from app.main import app


@pytest.fixture
def db_engine():
    # "sqlite://" = in-memory database. StaticPool = reuse ONE connection,
    # otherwise each connection would see its own empty in-memory DB.
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(dbapi_connection, _):
        dbapi_connection.execute("PRAGMA foreign_keys=ON")

    Base.metadata.create_all(engine)  # create all tables
    yield engine
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture
def db_session(db_engine):
    """A session tests can use to put data directly into the database."""
    TestingSession = sessionmaker(bind=db_engine, autoflush=False, autocommit=False)
    session = TestingSession()
    yield session
    session.close()


@pytest.fixture
def client(db_engine):
    """A fake browser/Postman that calls our API without starting a server."""
    TestingSession = sessionmaker(bind=db_engine, autoflush=False, autocommit=False)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# Helper: register + log in a user, return (user_id, auth headers)
# ---------------------------------------------------------------------------
@pytest.fixture
def create_user(client):
    def _create_user(name: str = "Test User", email: str = "user@test.com", password: str = "Password1"):
        register = client.post("/api/auth/register", json={"name": name, "email": email, "password": password})
        assert register.status_code == 201, register.text
        login = client.post("/api/auth/login", json={"email": email, "password": password})
        token = login.json()["data"]["access_token"]
        return register.json()["data"]["id"], {"Authorization": f"Bearer {token}"}

    return _create_user
