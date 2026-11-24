# Testing strategy for app/seed.py:
#   rows:        each passes the POST rules | no two share a series position
#                | each list is in its own language | Hebrew mirrors English
#   seed_if_empty: empty table | already seeded | a language holds a user's book
#                | English demo only (the live library before Hebrew existed)
#   startup:     SEED_DEMO_DATA=1 across two restarts | flag unset
from typing import Any

from fastapi.testclient import TestClient
from sqlmodel import select

from app import db
from app.main import app
from app.models import Book
from app.schemas import BookCreate
from app.seed import DEMO_BOOKS, SEED, SEED_HE, seed_if_empty

ALL_ROWS = SEED + SEED_HE


def test_every_seed_row_passes_the_post_rules():
    for row in ALL_ROWS:  # same rules as a POST body, including no unknown keys
        BookCreate.model_validate(row)


def test_seed_rows_do_not_share_a_series_position():
    for rows in DEMO_BOOKS.values():
        slots = [
            (row["series_name"].lower(), row["series_position"])
            for row in rows
            if row.get("series_position") is not None
        ]
        assert len(slots) == len(set(slots))


def test_each_demo_list_is_in_its_own_language():
    for language, rows in DEMO_BOOKS.items():
        for row in rows:
            assert BookCreate.model_validate(row).language == language


def test_hebrew_demo_mirrors_the_english_one():
    # the same books: only the words change, never the reading data
    same = ("status", "rating", "started_at", "finished_at", "series_position")
    assert len(SEED_HE) == len(SEED)
    for english, hebrew in zip(SEED, SEED_HE, strict=True):
        assert {key: english.get(key) for key in same} == {
            key: hebrew.get(key) for key in same
        }
        assert hebrew["title"] != english["title"]


def test_seed_is_idempotent(session):
    assert seed_if_empty(session) == len(ALL_ROWS)
    assert seed_if_empty(session) == 0


def test_seed_skips_a_language_that_has_books(client, session):
    client.post("/books", json={"title": "My own book", "author": "Me"})

    assert seed_if_empty(session) == len(SEED_HE)  # Hebrew was still empty
    english = session.exec(select(Book).where(Book.language == "en")).all()
    assert [book.title for book in english] == ["My own book"]


def test_seed_adds_hebrew_to_an_english_demo_library(client, session):
    for row in SEED:  # the live library before this change: English demo only
        assert client.post("/books", json=row).status_code == 201

    assert seed_if_empty(session) == len(SEED_HE)

    books = client.get("/books").json()
    assert [book["title"] for book in books] == [row["title"] for row in ALL_ROWS]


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

    assert [book["title"] for book in books] == [row["title"] for row in ALL_ROWS]


def test_flag_unset_leaves_the_library_empty(tmp_path, monkeypatch):
    monkeypatch.delenv("SEED_DEMO_DATA", raising=False)

    assert start_twice(tmp_path, monkeypatch) == []
