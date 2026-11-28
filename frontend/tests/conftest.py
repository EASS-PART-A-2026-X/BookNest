"""A fake backend for every test: no network, no running server.

Tests choose what the backend holds (`fake_backend.books`) or how it fails
(`fake_backend.fail`), and api.py talks to it through httpx's MockTransport.
"""

import json
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from typing import Any

import httpx
import pytest
import streamlit as st

import analytics
import api

NOW = "2026-11-24T10:00:00Z"


def book_json(book_id: int, title: str = "A book", **fields: Any) -> dict[str, Any]:
    """A book exactly as the backend sends it."""
    book = {
        "id": book_id,
        "title": title,
        "author": "Brandon Sanderson",
        "genre": None,
        "status": "finished",
        "rating": None,
        "review": None,
        "started_at": None,
        "finished_at": None,
        "series_name": None,
        "series_position": None,
        "created_at": NOW,
        "updated_at": NOW,
        "reading_days": None,
        "language": "en",
    }
    return book | fields


def series_json(name: str, read: int, known: int, **fields: Any) -> dict[str, Any]:
    """A series summary as GET /series sends it (plus "language" for the fake)."""
    summary = {
        "name": name,
        "read_count": read,
        "known_count": known,
        "next_to_read": None,
        "missing_count": 0,
        "upcoming_count": 0,
        "missing_positions": [],
        "language": "en",
    }
    return summary | fields


def author_json(rank: int, name: str, **fields: Any) -> dict[str, Any]:
    """An author as GET /authors sends it (plus "language" for the fake)."""
    author = {
        "rank": rank,
        "name": name,
        "books_read": 1,
        "average_rating": None,
        "rated_count": 0,
        "is_favorite": False,
        "language": "en",
    }
    return author | fields


@dataclass
class FakeBackend:
    books: list[dict[str, Any]] = field(default_factory=list)
    # GET /series and GET /authors answer from these, filtered by "language"
    series: list[dict[str, Any]] = field(default_factory=list)
    authors: list[dict[str, Any]] = field(default_factory=list)
    # When set, called first: raise, return a response, or None for the normal answer
    fail: Callable[[httpx.Request], httpx.Response | None] | None = None
    requests: list[httpx.Request] = field(default_factory=list)
    pauses: list[float] = field(default_factory=list)  # retry waits, in seconds
    # POST /books/{id}/find-cover and /books/find-covers answer from this:
    # book id -> the cover found
    covers: dict[int, str] = field(default_factory=dict)

    def handle(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if self.fail is not None:
            reply = self.fail(request)
            if reply is not None:  # None: answer normally this time
                return reply
        path = request.url.path
        if path == "/books" and request.method == "GET":
            # like the real backend: ?language= keeps one language
            language = request.url.params.get("language")
            books = [b for b in self.books if language in (None, b["language"])]
            offset = int(request.url.params.get("offset", 0))
            limit = int(request.url.params.get("limit", 50))
            return httpx.Response(200, json=books[offset : offset + limit])
        if path in ("/series", "/authors") and request.method == "GET":
            language = request.url.params.get("language")
            items = self.series if path == "/series" else self.authors
            return httpx.Response(
                200, json=[i for i in items if language in (None, i["language"])]
            )
        if path == "/books" and request.method == "POST":
            new_id = max((b["id"] for b in self.books), default=0) + 1
            book = book_json(new_id, **json.loads(request.content))
            self.books.append(book)
            return httpx.Response(201, json=book)
        if path == "/books/find-covers" and request.method == "POST":
            missing = [b for b in self.books if not b.get("cover_url")]
            for book in missing:
                if book["id"] in self.covers:
                    book["cover_url"] = self.covers[book["id"]]
            got = sum(1 for b in missing if b.get("cover_url"))
            return httpx.Response(200, json={"checked": len(missing), "found": got})
        if path.endswith("/find-cover") and request.method == "POST":
            book_id = int(path.split("/")[2])
            found = [b for b in self.books if b["id"] == book_id]
            if not found:
                return httpx.Response(404, json={"detail": "Book not found"})
            if book_id in self.covers:
                found[0]["cover_url"] = self.covers[book_id]
            return httpx.Response(200, json=found[0])
        if path.startswith("/books/"):
            book_id = int(path.rsplit("/", 1)[1])
            found = [b for b in self.books if b["id"] == book_id]
            if not found:
                return httpx.Response(404, json={"detail": "Book not found"})
            if request.method == "PATCH":
                found[0].update(json.loads(request.content))
                return httpx.Response(200, json=found[0])
            if request.method == "DELETE":
                self.books.remove(found[0])
                return httpx.Response(204)
        return httpx.Response(404, json={"detail": "Not Found"})

    def sent(self, method: str) -> list[dict[str, Any]]:
        """The JSON bodies of every request with this method, in order."""
        return [
            json.loads(r.content) if r.content else {}
            for r in self.requests
            if r.method == method
        ]


@pytest.fixture
def fake_backend(monkeypatch: pytest.MonkeyPatch) -> Iterator[FakeBackend]:
    backend = FakeBackend()
    transport = httpx.MockTransport(backend.handle)
    monkeypatch.setattr(
        api,
        "make_client",
        lambda: httpx.Client(base_url="http://backend", transport=transport),
    )
    # Retries while the server "wakes" would wait for real: record the pauses instead
    backend.pauses = []
    monkeypatch.setattr(api, "sleep", backend.pauses.append)
    st.cache_data.clear()  # a cached list from another test must not leak in
    yield backend
    st.cache_data.clear()


def answer(status: int, body: Any) -> Callable[[httpx.Request], httpx.Response]:
    """A backend that gives this one reply to everything."""
    return lambda request: httpx.Response(status, json=body)


def on_writes(
    fail: Callable[[httpx.Request], httpx.Response],
) -> Callable[[httpx.Request], httpx.Response | None]:
    """Fail only saves (POST, PATCH, DELETE); reads are answered normally."""
    return lambda request: None if request.method == "GET" else fail(request)


def refuse(request: httpx.Request) -> httpx.Response:
    """The server is down: the connection is refused."""
    raise httpx.ConnectError("Connection refused", request=request)


def replies(
    *steps: int | Callable[[httpx.Request], httpx.Response],
) -> Callable[[httpx.Request], httpx.Response | None]:
    """A backend that fails with these status codes (or raisers) in turn, then
    answers normally. E.g. replies(503, 503) is a server that wakes on try 3."""
    queue = list(steps)

    def fail(request: httpx.Request) -> httpx.Response | None:
        if not queue:
            return None
        step = queue.pop(0)
        if callable(step):
            return step(request)
        return httpx.Response(step, text="<html>Service Unavailable</html>")

    return fail


def lose_reply(request: httpx.Request) -> httpx.Response:
    """The request reached the server, but the reply never came back."""
    raise httpx.ReadTimeout("timed out waiting for the reply", request=request)


# --- analytics ---


@pytest.fixture(autouse=True)
def no_analytics(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Every test runs with PostHog off, even if the machine has a key set."""
    monkeypatch.delenv("POSTHOG_API_KEY", raising=False)
    monkeypatch.delenv("POSTHOG_HOST", raising=False)
    analytics._client.cache_clear()
    analytics._announce.cache_clear()
    yield
    analytics._client.cache_clear()
    analytics._announce.cache_clear()


@dataclass
class FakePosthog:
    """Stands in for posthog.Posthog: records what would be sent."""

    made: list[tuple[str, dict[str, Any]]] = field(default_factory=list)
    events: list[tuple[str, str, dict[str, Any]]] = field(default_factory=list)
    fail: bool = False

    def __call__(self, key: str, **options: Any) -> FakePosthog:
        self.made.append((key, options))
        return self

    def capture(
        self, event: str, *, distinct_id: str, properties: dict[str, Any]
    ) -> None:
        if self.fail:
            raise RuntimeError("PostHog is down")
        self.events.append((event, distinct_id, properties))

    def names(self) -> list[str]:
        return [event for event, _, _ in self.events]

    def last(self, name: str) -> dict[str, Any]:
        return [props for event, _, props in self.events if event == name][-1]


@pytest.fixture
def posthog(monkeypatch: pytest.MonkeyPatch) -> FakePosthog:
    """Analytics on, with a fake PostHog: no network."""
    fake = FakePosthog()
    monkeypatch.setenv("POSTHOG_API_KEY", "phc_test")
    monkeypatch.setattr(analytics, "Posthog", fake)
    return fake
