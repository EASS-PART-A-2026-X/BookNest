# Testing strategy for book covers (app/covers.py and the API).
#   variants: a plain title | both sides of a colon, no duplicates
#   reply:    first doc with a cover | none has one | odd shapes -> None
#   search:   found on the first title | found on a later variant | the request
#             carries title and author | HTTP error, timeout, not JSON -> None
#   create:   no cover sent -> looked up | a cover sent -> kept, no lookup
#             | COVER_LOOKUP=0 -> no lookup | lookup finds nothing -> saved anyway
#             | a link that is not http(s) -> 422
#   update:   paste a link | null clears it
#   find:     found -> saved | nothing -> the old cover stays | no book -> 404
#   old db:   the live table (with language, no cover) gets the column
from datetime import UTC, datetime

import httpx
import pytest
from sqlalchemy import Column, MetaData, Table, insert
from sqlmodel import Session, select

from app import covers, db
from app.covers import cover_from_reply, title_variants
from app.models import Book
from tests.conftest import make_test_engine

URL = "https://covers.openlibrary.org/b/id/{}-L.jpg"
REAL_FIND_COVER = covers.find_cover  # before conftest replaces it in each test


# --- covers.py ---


def test_title_variants():
    assert title_variants("Elantris") == ["Elantris"]
    assert title_variants("Mistborn: The Final Empire") == [
        "Mistborn: The Final Empire",
        "The Final Empire",
        "Mistborn",
    ]
    assert title_variants("A: A") == ["A: A", "A"]


def test_cover_from_reply_takes_the_first_doc_with_a_cover():
    reply = {"docs": [{"title": "x"}, {"cover_i": 42}, {"cover_i": 7}]}

    assert cover_from_reply(reply) == URL.format(42)


@pytest.mark.parametrize(
    "reply",
    [
        {"docs": []},
        {"docs": [{"cover_i": None}]},
        {"docs": [{"cover_i": "7"}]},
        {"docs": [{"cover_i": -1}]},
        {"docs": None},
        [],
        "text",
        {},
    ],
)
def test_cover_from_reply_without_a_cover_is_none(reply):
    assert cover_from_reply(reply) is None


def client_answering(handler):
    return httpx.Client(transport=httpx.MockTransport(handler))


def test_find_cover_on_the_first_title():
    seen = []

    def handler(request):
        seen.append(dict(request.url.params))
        return httpx.Response(200, json={"docs": [{"cover_i": 11480483}]})

    found = REAL_FIND_COVER(
        "The Name of the Wind", "Patrick Rothfuss", client_answering(handler)
    )

    assert found == URL.format(11480483)
    assert seen[0]["title"] == "The Name of the Wind"
    assert seen[0]["author"] == "Patrick Rothfuss"
    assert len(seen) == 1


def test_find_cover_tries_the_part_after_a_colon():
    def handler(request):
        if request.url.params["title"] == "The Final Empire":
            return httpx.Response(200, json={"docs": [{"cover_i": 14658160}]})
        return httpx.Response(200, json={"docs": [{"title": "no cover"}]})

    found = REAL_FIND_COVER(
        "Mistborn: The Final Empire", "Brandon Sanderson", client_answering(handler)
    )

    assert found == URL.format(14658160)


def test_find_cover_finding_nothing_is_none():
    def handler(request):
        return httpx.Response(200, json={"docs": []})

    assert (
        REAL_FIND_COVER("אלנטריס", "ברנדון סנדרסון", client_answering(handler)) is None
    )


@pytest.mark.parametrize(
    "answer",
    [
        lambda request: httpx.Response(500),
        lambda request: httpx.Response(200, text="<html>not json</html>"),
        lambda request: (_ for _ in ()).throw(httpx.ConnectTimeout("slow")),
    ],
    ids=["500", "not json", "timeout"],
)
def test_find_cover_never_raises(answer):
    assert REAL_FIND_COVER("Dune", "Frank Herbert", client_answering(answer)) is None


# --- the API ---


@pytest.fixture
def lookups(monkeypatch):
    """find_cover answers from this dict (title -> url) and records each call."""
    calls: list[tuple[str, str]] = []
    found: dict[str, str] = {}

    def fake(title, author, client=None):
        calls.append((title, author))
        return found.get(title)

    monkeypatch.setattr(covers, "find_cover", fake)
    return calls, found


def add(client, **fields):
    body = {"title": "Dune", "author": "Frank Herbert"} | fields
    return client.post("/books", json=body)


def test_new_book_gets_a_cover_from_open_library(client, lookups):
    calls, found = lookups
    found["Dune"] = URL.format(1)

    response = add(client)

    assert response.status_code == 201
    assert response.json()["cover_url"] == URL.format(1)
    assert calls == [("Dune", "Frank Herbert")]


def test_a_cover_sent_is_kept_and_not_looked_up(client, lookups):
    calls, _ = lookups

    response = add(client, cover_url="https://example.com/dune.jpg")

    assert response.json()["cover_url"] == "https://example.com/dune.jpg"
    assert calls == []


def test_lookup_can_be_turned_off(client, lookups, monkeypatch):
    calls, found = lookups
    found["Dune"] = URL.format(1)
    monkeypatch.setenv("COVER_LOOKUP", "0")

    response = add(client)

    assert response.json()["cover_url"] is None
    assert calls == []


def test_no_cover_found_still_saves_the_book(client, lookups):
    response = add(client)

    assert response.status_code == 201
    assert response.json()["cover_url"] is None


@pytest.mark.parametrize(
    "link", ["javascript:alert(1)", "ftp://x/y.jpg", "https://a b.jpg", "x" * 10]
)
def test_a_cover_link_must_be_http(client, link):
    response = add(client, cover_url=link)

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"][-1] == "cover_url"


def test_patch_pastes_and_clears_a_cover(client):
    book = add(client).json()

    pasted = client.patch(
        f"/books/{book['id']}", json={"cover_url": "https://example.com/c.jpg"}
    )
    cleared = client.patch(f"/books/{book['id']}", json={"cover_url": None})

    assert pasted.json()["cover_url"] == "https://example.com/c.jpg"
    assert cleared.json()["cover_url"] is None


def test_find_cover_saves_what_it_finds(client, lookups):
    _, found = lookups
    book = add(client).json()
    found["Dune"] = URL.format(9)

    response = client.post(f"/books/{book['id']}/find-cover")

    assert response.status_code == 200
    assert response.json()["cover_url"] == URL.format(9)
    assert client.get(f"/books/{book['id']}").json()["cover_url"] == URL.format(9)


def test_find_cover_with_nothing_found_keeps_the_old_cover(client, lookups):
    book = add(client, cover_url="https://example.com/mine.jpg").json()

    response = client.post(f"/books/{book['id']}/find-cover")

    assert response.status_code == 200
    assert response.json()["cover_url"] == "https://example.com/mine.jpg"


def test_find_cover_for_a_missing_book_is_404(client):
    assert client.post("/books/999/find-cover").status_code == 404


# --- old db ---


def test_live_table_without_covers_gets_the_column(monkeypatch):
    engine = make_test_engine()
    Book.metadata.drop_all(engine)
    old = MetaData()
    table = Table(
        "book",
        old,
        *[
            Column(column.name, column.type, primary_key=column.primary_key)
            for column in Book.__table__.columns  # type: ignore[attr-defined]
            if column.name != "cover_url"
        ],
    )
    old.create_all(engine)
    now = datetime.now(UTC)
    with engine.begin() as connection:
        connection.execute(
            insert(table).values(
                title="Dune",
                author="Frank Herbert",
                status="finished",
                language="en",
                created_at=now,
                updated_at=now,
            )
        )
    monkeypatch.setattr(db, "engine", engine)

    db.create_db_and_tables()
    db.create_db_and_tables()  # a second start finds the column and does nothing

    with Session(engine) as session:
        books = session.exec(select(Book)).all()
        assert [(b.title, b.cover_url) for b in books] == [("Dune", None)]
    engine.dispose()
