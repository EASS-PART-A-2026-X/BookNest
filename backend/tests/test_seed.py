# Testing strategy for app/seed.py:
#   rows:        each passes the POST rules | no two share a series position
#   seed_if_empty: empty table | already seeded | holds a user's book
#   startup:     SEED_DEMO_DATA=1 across two restarts | flag unset
from typing import Any

from fastapi.testclient import TestClient
from sqlmodel import select

from app import db
from app.main import app
from app.models import Book
from app.schemas import BookCreate
from app.seed import SEED, seed_if_empty


def test_every_seed_row_passes_the_post_rules():
    for row in SEED:  # same rules as a POST body, including no unknown keys
        BookCreate.model_validate(row)


def test_seed_rows_do_not_share_a_series_position():
    slots = [
        (row["series_name"].lower(), row["series_position"])
        for row in SEED
        if row.get("series_position") is not None
    ]
    assert len(slots) == len(set(slots))


def test_seed_is_idempotent(session):
    assert seed_if_empty(session) == len(SEED)
    assert seed_if_empty(session) == 0


def test_seed_skips_a_library_that_has_books(client, session):
    client.post("/books", json={"title": "My own book", "author": "Me"})

    assert seed_if_empty(session) == 0
    assert [book.title for book in session.exec(select(Book)).all()] == ["My own book"]


def start_twice(tmp_path, monkeypatch) -> list[dict[str, Any]]:
    url = f"sqlite:///{tmp_path / 'booknest.db'}"
    for _ in range(2):  # two "processes" on the same file
        monkeypatch.setattr(db, "engine", db.make_engine(url))
        with TestClient(app) as client:  # `with` runs the lifespan
            books: list[dict[str, Any]] = client.get("/books").json()
    return books


def test_flag_on_seeds_once_across_restarts(tmp_path, monkeypatch):
    monkeypatch.setenv("SEED_DEMO_DATA", "1")

    books = start_twice(tmp_path, monkeypatch)

    assert [book["title"] for book in books] == [row["title"] for row in SEED]


def test_flag_unset_leaves_the_library_empty(tmp_path, monkeypatch):
    monkeypatch.delenv("SEED_DEMO_DATA", raising=False)

    assert start_twice(tmp_path, monkeypatch) == []
