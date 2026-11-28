# Testing strategy for book covers (app/covers.py and the API).
#   variants: a plain title | both sides of a colon, no duplicates
#   reply:    first doc with a cover | none has one | odd shapes -> None
#   search:   found on the first title | found on a later variant | the request
#             carries title and author | HTTP error, timeout, not JSON -> None
#   create:   no cover sent -> looked up | a cover sent -> kept, no lookup
#             | COVER_LOOKUP=0 -> no lookup | lookup finds nothing -> saved anyway
#             | a link that is not http(s) -> 422
#   update:   paste a link | null clears it
#   google:   with a key, asked first, with title, author and the key | its
#             thumbnail as https, no page curl | nothing -> Open Library
#             | Google fails (403, 429, timeout) -> Open Library | no key ->
#             never asked | the key is never in the log
#   find:     found -> saved | nothing -> the old cover stays | no book -> 404
#   find all: only books without a cover are searched | the count of found
#   options:  Google then Open Library, each with its book's title and author
#             | the same image once | a failing source is skipped | no key ->
#             Open Library only | an empty search asks nobody | GET /covers
#             lists them and saves nothing | an empty q -> 422
#   old db:   the live table (with language, no cover) gets the column
from datetime import UTC, datetime

import httpx
import pytest
from sqlalchemy import Column, MetaData, Table, insert
from sqlmodel import Session, select

from app import covers, db
from app.covers import cover_from_reply, google_cover_from_reply, title_variants
from app.models import Book
from tests.conftest import make_test_engine

URL = "https://covers.openlibrary.org/b/id/{}-L.jpg"
REAL_FIND_COVER = covers.find_cover  # before conftest replaces it in each test
REAL_SEARCH_OPTIONS = covers.search_options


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
    seen: list[dict[str, str]] = []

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


# --- Google Books ---

KEY = "test-key-not-real"
THUMB = "http://books.google.com/books/content?id=abc&printsec=frontcover&img=1&zoom=1&edge=curl&source=gbs_api"
GOOGLE_COVER = "https://books.google.com/books/content?id=abc&printsec=frontcover&img=1&zoom=1&source=gbs_api"


def google_reply(*links):
    return {"items": [{"volumeInfo": {"imageLinks": link}} for link in links]}


def test_google_cover_is_https_without_the_page_curl():
    reply = google_reply({}, {"thumbnail": THUMB})

    assert google_cover_from_reply(reply) == GOOGLE_COVER


@pytest.mark.parametrize(
    "reply",
    [
        {"totalItems": 0},
        {"items": []},
        google_reply({}),
        google_reply({"thumbnail": "x"}),
        [],
        "text",
    ],
)
def test_google_reply_without_a_cover_is_none(reply):
    assert google_cover_from_reply(reply) is None


def by_host(google, open_library, seen):
    """A client whose Google and Open Library answers come from two handlers."""

    def handler(request):
        seen.append((request.url.host, dict(request.url.params)))
        if request.url.host == "www.googleapis.com":
            return google(request)
        return open_library(request)

    return client_answering(handler)


def ol_cover(request):
    return httpx.Response(200, json={"docs": [{"cover_i": 7}]})


def test_with_a_key_google_is_asked_first(monkeypatch):
    monkeypatch.setenv("GOOGLE_BOOKS_API_KEY", KEY)
    seen: list[tuple[str, dict[str, str]]] = []

    def google(request):
        return httpx.Response(200, json=google_reply({"thumbnail": THUMB}))

    found = REAL_FIND_COVER(
        "באר האלוהות", "ברנדון סנדרסון", by_host(google, ol_cover, seen)
    )

    assert found == GOOGLE_COVER
    [(host, params)] = seen  # Open Library was not needed
    assert host == "www.googleapis.com"
    assert params["q"] == 'intitle:"באר האלוהות" inauthor:"ברנדון סנדרסון"'
    assert params["key"] == KEY


@pytest.mark.parametrize(
    "google",
    [
        lambda request: httpx.Response(200, json={"totalItems": 0}),
        lambda request: httpx.Response(403, json={"error": "bad key"}),
        lambda request: httpx.Response(429),
        lambda request: (_ for _ in ()).throw(httpx.ConnectTimeout("slow")),
    ],
    ids=["nothing", "403", "429", "timeout"],
)
def test_google_without_a_cover_falls_back_to_open_library(monkeypatch, google):
    monkeypatch.setenv("GOOGLE_BOOKS_API_KEY", KEY)
    seen: list[tuple[str, dict[str, str]]] = []

    found = REAL_FIND_COVER("Dune", "Frank Herbert", by_host(google, ol_cover, seen))

    assert found == URL.format(7)
    assert seen[-1][0] == "openlibrary.org"


def test_without_a_key_google_is_never_asked(monkeypatch):
    monkeypatch.delenv("GOOGLE_BOOKS_API_KEY", raising=False)
    seen: list[tuple[str, dict[str, str]]] = []

    REAL_FIND_COVER("Dune", "Frank Herbert", by_host(ol_cover, ol_cover, seen))

    assert {host for host, _ in seen} == {"openlibrary.org"}


def test_the_key_is_never_in_the_log(monkeypatch, caplog):
    monkeypatch.setenv("GOOGLE_BOOKS_API_KEY", KEY)

    def google(request):
        return httpx.Response(403)

    REAL_FIND_COVER("Dune", "Frank Herbert", by_host(google, ol_cover, []))

    assert "Google Books cover lookup failed" in caplog.text
    assert KEY not in caplog.text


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


# --- find covers for every book without one ---


def test_find_covers_searches_only_books_without_one(client, lookups):
    calls, found = lookups
    add(client, title="Has one", cover_url="https://example.com/c.jpg")
    add(client, title="Dune")
    add(client, title="אלנטריס")
    calls.clear()
    found["Dune"] = URL.format(1)

    reply = client.post("/books/find-covers")

    assert reply.status_code == 200
    assert reply.json() == {"checked": 2, "found": 1}
    assert sorted(title for title, _ in calls) == ["Dune", "אלנטריס"]
    saved = {b["title"]: b["cover_url"] for b in client.get("/books").json()}
    assert saved == {
        "Has one": "https://example.com/c.jpg",
        "Dune": URL.format(1),
        "אלנטריס": None,
    }


def test_find_covers_in_an_empty_library(client):
    assert client.post("/books/find-covers").json() == {"checked": 0, "found": 0}


# --- cover options to choose from ---

GOOGLE_HEARTLESS = {
    "items": [
        {"volumeInfo": {"title": "No image"}},
        {
            "volumeInfo": {
                "title": "Heartless",
                "authors": ["Marissa Meyer"],
                "imageLinks": {"thumbnail": THUMB},
            }
        },
    ]
}
OL_HEARTLESS = {
    "docs": [
        {"cover_i": 7, "title": "Heartless", "author_name": ["Marissa Meyer"]},
        {"title": "no cover"},
    ]
}


def test_options_from_both_sources_with_their_books(monkeypatch):
    monkeypatch.setenv("GOOGLE_BOOKS_API_KEY", KEY)
    seen: list[tuple[str, dict[str, str]]] = []

    def google(request):
        return httpx.Response(200, json=GOOGLE_HEARTLESS)

    def open_library(request):
        return httpx.Response(200, json=OL_HEARTLESS)

    options = REAL_SEARCH_OPTIONS(
        " Heartless Marissa Meyer ", by_host(google, open_library, seen)
    )

    assert options == [
        covers.CoverOption(GOOGLE_COVER, "Heartless", "Marissa Meyer", "Google Books"),
        covers.CoverOption(URL.format(7), "Heartless", "Marissa Meyer", "Open Library"),
    ]
    assert [params["q"] for _, params in seen] == ["Heartless Marissa Meyer"] * 2


def test_the_same_image_is_listed_once(monkeypatch):
    monkeypatch.delenv("GOOGLE_BOOKS_API_KEY", raising=False)
    twice = {"docs": [{"cover_i": 7, "title": "A"}, {"cover_i": 7, "title": "B"}]}

    def open_library(request):
        return httpx.Response(200, json=twice)

    options = REAL_SEARCH_OPTIONS("x", by_host(open_library, open_library, []))

    assert [(o.url, o.title) for o in options] == [(URL.format(7), "A")]


def test_a_failing_source_is_skipped(monkeypatch):
    monkeypatch.setenv("GOOGLE_BOOKS_API_KEY", KEY)

    def google(request):
        return httpx.Response(429)

    def open_library(request):
        return httpx.Response(200, json=OL_HEARTLESS)

    options = REAL_SEARCH_OPTIONS("Heartless", by_host(google, open_library, []))

    assert [o.source for o in options] == ["Open Library"]


def test_options_without_a_key_ask_open_library_only(monkeypatch):
    monkeypatch.delenv("GOOGLE_BOOKS_API_KEY", raising=False)
    seen: list[tuple[str, dict[str, str]]] = []

    def answer(request):
        return httpx.Response(200, json=OL_HEARTLESS)

    REAL_SEARCH_OPTIONS("Heartless", by_host(answer, answer, seen))

    assert {host for host, _ in seen} == {"openlibrary.org"}


def test_an_empty_search_asks_nobody():
    def answer(request):
        raise AssertionError("no request expected")

    assert REAL_SEARCH_OPTIONS("   ", client_answering(answer)) == []


def test_get_covers_lists_options_and_saves_nothing(client, monkeypatch):
    option = covers.CoverOption(
        URL.format(7), "Heartless", "Marissa Meyer", "Open Library"
    )
    monkeypatch.setattr(covers, "search_options", lambda query, client=None: [option])

    reply = client.get("/covers", params={"q": "Heartless"})

    assert reply.status_code == 200
    assert reply.json() == [
        {
            "url": URL.format(7),
            "title": "Heartless",
            "author": "Marissa Meyer",
            "source": "Open Library",
        }
    ]
    assert client.get("/books").json() == []


def test_get_covers_needs_a_search(client):
    assert client.get("/covers", params={"q": ""}).status_code == 422
    assert client.get("/covers").status_code == 422
