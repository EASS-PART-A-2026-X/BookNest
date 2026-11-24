"""The only module that talks to the backend. Pages call these functions, never HTTP.

Every failure becomes an ApiError subclass, so a page can show a clear next step
instead of a traceback.
"""

import os
from datetime import date, datetime
from enum import StrEnum
from typing import Any

import httpx
from pydantic import BaseModel, ConfigDict, TypeAdapter, ValidationError

DEFAULT_BACKEND_URL = "http://localhost:8000"
# Generous: a sleeping free server (Render) can take up to a minute to wake
TIMEOUT = httpx.Timeout(30.0, connect=10.0)
PAGE_SIZE = 100  # the most books the backend sends in one reply


class ApiError(Exception):
    """The backend could not give a usable answer."""


class BackendUnavailable(ApiError):
    """No reply at all: the server is stopped, asleep or unreachable."""


class BadResponse(ApiError):
    """A reply came, but not in the shape this frontend expects."""


class Language(StrEnum):
    EN = "en"
    HE = "he"


class Status(StrEnum):
    READING = "reading"
    FINISHED = "finished"
    WANT_TO_READ = "want_to_read"
    UNRELEASED = "unreleased"


class Book(BaseModel):
    """A book as the backend sends it. Unknown new fields are ignored."""

    model_config = ConfigDict(extra="ignore")

    id: int
    title: str
    author: str
    genre: str | None = None
    status: Status
    rating: int | None = None
    review: str | None = None
    started_at: date | None = None
    finished_at: date | None = None
    series_name: str | None = None
    series_position: int | None = None
    created_at: datetime
    updated_at: datetime
    reading_days: int | None = None
    language: Language = Language.EN


BOOK_LIST = TypeAdapter(list[Book])


def backend_url() -> str:
    return os.getenv("BACKEND_URL", DEFAULT_BACKEND_URL).rstrip("/")


def make_client() -> httpx.Client:
    # One place to build the client, so tests can swap in a fake transport
    return httpx.Client(base_url=backend_url(), timeout=TIMEOUT)


def get_json(path: str, params: dict[str, Any] | None = None) -> Any:
    try:
        with make_client() as client:
            response = client.get(path, params=params)
    except httpx.TransportError as exc:  # refused, timed out, DNS, dropped
        raise BackendUnavailable(str(exc)) from exc
    if response.status_code != httpx.codes.OK:
        raise ApiError(f"GET {path} returned {response.status_code}")
    try:
        return response.json()
    except ValueError as exc:
        raise BadResponse(f"GET {path} did not return JSON") from exc


def list_books(language: str) -> list[Book]:
    """Every book in one language, page after page, in the order they were added."""
    books: list[Book] = []
    while True:
        params = {"language": language, "offset": len(books), "limit": PAGE_SIZE}
        try:
            page = BOOK_LIST.validate_python(get_json("/books", params))
        except ValidationError as exc:
            raise BadResponse(f"GET /books sent an unexpected shape: {exc}") from exc
        books += page
        if len(page) < PAGE_SIZE:  # a short page is the last one
            return books
