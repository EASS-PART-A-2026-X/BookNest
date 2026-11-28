"""The only module that talks to the backend. Pages call these functions, never HTTP.

Every failure becomes an ApiError subclass, so a page can show a clear next step
instead of a traceback.
"""

import dataclasses
import logging
import os
import time
from datetime import date, datetime
from enum import StrEnum
from typing import Any

import httpx
from pydantic import BaseModel, ConfigDict, TypeAdapter, ValidationError
from pydantic_core import to_jsonable_python

DEFAULT_BACKEND_URL = "http://localhost:8000"
# Generous: a sleeping free server (Render) can take up to a minute to wake
TIMEOUT = httpx.Timeout(30.0, connect=10.0)
# Looking for every missing cover asks Google and Open Library once or more per
# book, so that one request may take longer
COVERS_TIMEOUT = httpx.Timeout(180.0, connect=10.0)
PAGE_SIZE = 100  # the most books the backend sends in one reply
# A sleeping Render service answers 502/503/504 itself until our server is up.
# Reads are tried again after these pauses (74 s in all); writes never are.
WAKE_DELAYS = (2, 4, 8, 15, 15, 15, 15)
WAKE_WINDOW = 75.0  # seconds: also the limit when each try itself times out
GATEWAY_CODES = {502, 503, 504}
WRITES = {"POST", "PATCH", "PUT", "DELETE"}
sleep = time.sleep  # tests replace it, so retries take no time

log = logging.getLogger("booknest.api")


class ApiError(Exception):
    """The backend could not give a usable answer."""


class BackendUnavailable(ApiError):
    """No reply at all: the server is stopped, asleep or unreachable."""


class ServerWaking(BackendUnavailable):
    """502/503/504 from Render's proxy: our server is not up yet (asleep or
    starting). Not a bug; it passes within about a minute."""


class BadResponse(ApiError):
    """A reply came, but not in the shape this frontend expects."""


class ServerError(ApiError):
    """500: the backend itself failed, a bug or a broken database."""


class OutcomeUnknown(ApiError):
    """A write was sent but its reply was lost: it may or may not have been saved."""


@dataclasses.dataclass(frozen=True)
class FieldError:
    """One problem the backend found in a book (one item of a 422 reply)."""

    field: str | None  # None: a rule about the whole book, e.g. two dates
    type: str  # pydantic's error type, e.g. "less_than_equal"
    message: str  # the backend's own words, kept as a fallback
    ctx: dict[str, Any] = dataclasses.field(default_factory=dict)  # e.g. {"le": 5}


class InvalidInput(ApiError):
    """422: the book breaks a rule. `errors` says which field and why."""

    def __init__(self, errors: list[FieldError]) -> None:
        super().__init__(f"{len(errors)} invalid field(s)")
        self.errors = errors


class Conflict(ApiError):
    """409: e.g. the series position is already taken."""


class NotFound(ApiError):
    """404: the book does not exist (any more)."""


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
    cover_url: str | None = None  # an image link (Open Library, or pasted)


class SeriesSummary(BaseModel):
    """Progress in one series, as GET /series sends it."""

    model_config = ConfigDict(extra="ignore")

    name: str
    read_count: int
    known_count: int
    next_to_read: Book | None = None
    missing_count: int = 0
    upcoming_count: int = 0
    missing_positions: list[int] = []


class CoverChoice(BaseModel):
    """One cover to choose from, as GET /covers sends it: the image and the
    book it belongs to."""

    model_config = ConfigDict(extra="ignore")

    url: str
    title: str = ""
    author: str = ""
    source: str = ""


COVER_CHOICES = TypeAdapter(list[CoverChoice])


class CoverSearch(BaseModel):
    """What POST /books/find-covers did: books without a cover, and how many
    of them got one."""

    model_config = ConfigDict(extra="ignore")

    checked: int
    found: int


class AuthorStats(BaseModel):
    """One author's reading and ratings, as GET /authors sends it."""

    model_config = ConfigDict(extra="ignore")

    rank: int
    name: str
    books_read: int
    average_rating: float | None = None
    rated_count: int = 0
    is_favorite: bool = False


BOOK_LIST = TypeAdapter(list[Book])
SERIES_LIST = TypeAdapter(list[SeriesSummary])
AUTHOR_LIST = TypeAdapter(list[AuthorStats])


def backend_url() -> str:
    return os.getenv("BACKEND_URL", DEFAULT_BACKEND_URL).rstrip("/")


def wake_url() -> str:
    """Where the visitor's browser knocks to wake a sleeping API (streamlit_app.py)."""
    return f"{backend_url()}/health"


def make_client() -> httpx.Client:
    # One place to build the client, so tests can swap in a fake transport
    return httpx.Client(base_url=backend_url(), timeout=TIMEOUT)


def send(
    method: str,
    path: str,
    *,
    params: dict[str, Any] | None = None,
    body: Any = None,
    timeout: httpx.Timeout = TIMEOUT,
) -> httpx.Response:
    """One request; every failure that is not a usable reply becomes an ApiError.

    A read that finds the server asleep is tried again until it wakes. A write is
    sent once: sending it again could save the same book twice.
    """
    if method in WRITES:
        return check(method, path, request_once(method, path, params, body, timeout))
    start = time.monotonic()
    for delay in (*WAKE_DELAYS, None):
        try:
            return check(
                method, path, request_once(method, path, params, body, timeout)
            )
        except BackendUnavailable as exc:
            if delay is None or time.monotonic() - start + delay > WAKE_WINDOW:
                raise
            log.warning("%s %s: %s; trying again in %s s", method, path, exc, delay)
            sleep(delay)
    raise AssertionError("unreachable")  # the loop always returns or raises


def request_once(
    method: str,
    path: str,
    params: dict[str, Any] | None,
    body: Any,
    timeout: httpx.Timeout = TIMEOUT,
) -> httpx.Response:
    json = None if body is None else to_jsonable_python(body)  # dates -> "2026-01-17"
    try:
        with make_client() as client:
            return client.request(
                method, path, params=params, json=json, timeout=timeout
            )
    except (httpx.ConnectError, httpx.ConnectTimeout) as exc:
        # never reached the server: nothing was saved
        raise BackendUnavailable(f"no connection: {exc}") from exc
    except httpx.TransportError as exc:  # sent, but the reply was lost
        if method in WRITES:
            raise OutcomeUnknown(f"{method} {path}: reply lost: {exc!r}") from exc
        raise BackendUnavailable(f"no reply: {exc!r}") from exc


def check(method: str, path: str, response: httpx.Response) -> httpx.Response:
    """The response if it is a success; otherwise the matching ApiError."""
    if response.is_success:
        return response
    code = response.status_code
    if code in GATEWAY_CODES or code >= 500:
        log_reply(method, path, response)
    if code in GATEWAY_CODES:
        if method in WRITES:  # the proxy may have passed it on before failing
            raise OutcomeUnknown(f"{method} {path} returned {code}")
        raise ServerWaking(f"{method} {path} returned {code}")
    if code == httpx.codes.UNPROCESSABLE_ENTITY:
        raise InvalidInput(field_errors(response))
    if code == httpx.codes.CONFLICT:
        raise Conflict(detail(response))
    if code == httpx.codes.NOT_FOUND:
        raise NotFound(detail(response))
    if code >= 500:
        raise ServerError(f"{method} {path} returned {code}")
    log_reply(method, path, response)
    raise ApiError(f"{method} {path} returned {code}")


def log_reply(method: str, path: str, response: httpx.Response) -> None:
    """What came back, for the Render log. No query, no request body."""
    headers = {
        name: value
        for name, value in response.headers.items()
        if name.startswith("x-render") or name in {"content-type", "retry-after"}
    }
    log.warning(
        "%s %s -> %s %s %r",
        method,
        path,
        response.status_code,
        headers,
        response.text[:200],
    )


def detail(response: httpx.Response) -> str:
    try:
        return str(response.json()["detail"])
    except ValueError, KeyError, TypeError:
        return response.text


def field_errors(response: httpx.Response) -> list[FieldError]:
    """FastAPI's 422 body: {"detail": [{"loc": ["body", "rating"], ...}, ...]}."""
    try:
        items = response.json()["detail"]
        errors = []
        for item in items:
            loc = item["loc"]
            # ["body", "rating"] is a field; ["body"] alone is a rule about the book
            name = loc[1] if len(loc) > 1 and loc[0] == "body" else None
            errors.append(
                FieldError(name, item["type"], item["msg"], item.get("ctx") or {})
            )
    except (ValueError, KeyError, TypeError, IndexError) as exc:
        raise BadResponse("422 reply in an unexpected shape") from exc
    return errors


def json_of(response: httpx.Response) -> Any:
    try:
        return response.json()
    except ValueError as exc:
        log_reply(response.request.method, response.request.url.path, response)
        raise BadResponse(f"{response.request.url.path} did not return JSON") from exc


def get_json(path: str, params: dict[str, Any] | None = None) -> Any:
    return json_of(send("GET", path, params=params))


def to_book(response: httpx.Response) -> Book:
    try:
        return Book.model_validate(json_of(response))
    except ValidationError as exc:
        raise BadResponse(f"not a book: {exc}") from exc


def list_books() -> list[Book]:
    """Every book, in both languages, page after page, in the order they were
    added. One library: the language button changes the site's words only."""
    books: list[Book] = []
    while True:
        params = {"offset": len(books), "limit": PAGE_SIZE}
        try:
            page = BOOK_LIST.validate_python(get_json("/books", params))
        except ValidationError as exc:
            raise BadResponse(f"GET /books sent an unexpected shape: {exc}") from exc
        books += page
        if len(page) < PAGE_SIZE:  # a short page is the last one
            return books


def get_list(path: str, adapter: TypeAdapter[Any]) -> Any:
    try:
        return adapter.validate_python(get_json(path))
    except ValidationError as exc:
        raise BadResponse(f"GET {path} sent an unexpected shape: {exc}") from exc


def list_series() -> list[SeriesSummary]:
    """Every series, with its progress, by name."""
    series: list[SeriesSummary] = get_list("/series", SERIES_LIST)
    return series


def list_authors() -> list[AuthorStats]:
    """Authors of finished books, best first."""
    authors: list[AuthorStats] = get_list("/authors", AUTHOR_LIST)
    return authors


def create_book(book: dict[str, Any]) -> Book:
    """POST a new book; returns it as saved, with its id."""
    return to_book(send("POST", "/books", body=book))


def update_book(book_id: int, changes: dict[str, Any]) -> Book:
    """PATCH only the changed fields; None clears a field."""
    return to_book(send("PATCH", f"/books/{book_id}", body=changes))


def search_covers(query: str) -> list[CoverChoice]:
    """Covers to choose from for a free-text search. Saves nothing."""
    try:
        choices: list[CoverChoice] = COVER_CHOICES.validate_python(
            get_json("/covers", {"q": query})
        )
    except ValidationError as exc:
        raise BadResponse(f"GET /covers sent an unexpected shape: {exc}") from exc
    return choices


def find_missing_covers() -> CoverSearch:
    """Ask the backend to look for a cover for every book that has none."""
    reply = send("POST", "/books/find-covers", timeout=COVERS_TIMEOUT)
    try:
        return CoverSearch.model_validate(json_of(reply))
    except ValidationError as exc:
        raise BadResponse(
            f"POST /books/find-covers sent an unexpected shape: {exc}"
        ) from exc


def delete_book(book_id: int) -> None:
    send("DELETE", f"/books/{book_id}")
