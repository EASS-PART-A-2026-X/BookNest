# Testing strategy for app/seed.py:
#   rows:        each passes the POST rules | no two share a series position
#                | three books in English and three in Hebrew, no book twice
#   seed_if_empty: empty table | already seeded | the library holds a user's
#                book, in English or in Hebrew
#   startup:     SEED_DEMO_DATA=1 across two restarts | flag unset
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app import db
from app.main import app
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


def test_three_books_in_each_language_and_none_twice():
    languages = [BookCreate.model_validate(row).language for row in SEED]
    assert sorted(languages) == ["en"] * 3 + ["he"] * 3
    # one library: the same book in both languages would show up twice
    assert len({row["cover_url"] for row in SEED if "cover_url" in row}) == 5
    assert len({row["title"] for row in SEED}) == 6


def test_seed_is_idempotent(session):
    assert seed_if_empty(session) == len(SEED)
    assert seed_if_empty(session) == 0


@pytest.mark.parametrize("language", ["en", "he"])
def test_seed_leaves_a_used_library_alone(client, session, language):
    # one library for both languages: a book in either one means "in use"
    book = {"title": "My own book", "author": "Me", "language": language}
    client.post("/books", json=book)

    assert seed_if_empty(session) == 0
    assert [book["title"] for book in client.get("/books").json()] == ["My own book"]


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
