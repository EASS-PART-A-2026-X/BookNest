import os
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine
from sqlmodel import Session, SQLModel, create_engine
from sqlmodel.pool import StaticPool

from app import covers
from app.db import get_session, make_engine
from app.main import app

# Unset: SQLite in memory. Set to a Postgres URL (CI does) to run every API test
# against the database the deployed site uses
TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL")


def make_test_engine() -> Engine:
    if TEST_DATABASE_URL is None:
        # StaticPool keeps one connection, so every query sees the same database
        return create_engine(
            "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
        )
    return make_engine(TEST_DATABASE_URL)


@pytest.fixture
def session() -> Iterator[Session]:
    # a fresh, empty database for every test
    engine = make_test_engine()
    SQLModel.metadata.drop_all(engine)  # Postgres keeps tables between tests
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        yield session
    engine.dispose()  # else: ResourceWarning (an error under filterwarnings)


@pytest.fixture
def client(session: Session) -> Iterator[TestClient]:
    app.dependency_overrides[get_session] = lambda: session
    yield TestClient(app)  # no `with`: the lifespan does not run
    app.dependency_overrides.clear()


@pytest.fixture(autouse=True)
def no_cover_lookup(monkeypatch: pytest.MonkeyPatch) -> None:
    """No test reaches Open Library: adding a book finds no cover, unless a test
    puts its own find_cover in place (tests/test_covers.py)."""
    monkeypatch.setattr(covers, "find_cover", lambda title, author, client=None: None)
    monkeypatch.setattr(covers, "search_options", lambda query, client=None: [])
    # and no test uses a real Google key from the machine it runs on
    monkeypatch.delenv("GOOGLE_BOOKS_API_KEY", raising=False)
