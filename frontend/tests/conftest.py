"""A fake backend for every test: no network, no running server.

Tests choose what the backend holds (`fake_backend.books`) or how it fails
(`fake_backend.fail`), and api.py talks to it through httpx's MockTransport.
"""

from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from typing import Any

import httpx
import pytest
import streamlit as st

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


@dataclass
class FakeBackend:
    books: list[dict[str, Any]] = field(default_factory=list)
    # When set, called instead of the normal answer: raise or return a response
    fail: Callable[[httpx.Request], httpx.Response] | None = None
    requests: list[httpx.Request] = field(default_factory=list)

    def handle(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if self.fail is not None:
            return self.fail(request)
        if request.url.path == "/books":
            # like the real backend: ?language= keeps one language
            language = request.url.params.get("language")
            books = [b for b in self.books if language in (None, b["language"])]
            offset = int(request.url.params.get("offset", 0))
            limit = int(request.url.params.get("limit", 50))
            return httpx.Response(200, json=books[offset : offset + limit])
        return httpx.Response(404, json={"detail": "Not Found"})


@pytest.fixture
def fake_backend(monkeypatch: pytest.MonkeyPatch) -> Iterator[FakeBackend]:
    backend = FakeBackend()
    transport = httpx.MockTransport(backend.handle)
    monkeypatch.setattr(
        api,
        "make_client",
        lambda: httpx.Client(base_url="http://backend", transport=transport),
    )
    st.cache_data.clear()  # a cached list from another test must not leak in
    yield backend
    st.cache_data.clear()


def refuse(request: httpx.Request) -> httpx.Response:
    """The server is down: the connection is refused."""
    raise httpx.ConnectError("Connection refused", request=request)
