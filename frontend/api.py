"""The only module that talks to the backend. Pages call these functions, never HTTP.

Every failure becomes an ApiError subclass, so a page can show a clear next step
instead of a traceback.
"""

import dataclasses
import os
from datetime import date, datetime
from enum import StrEnum
from typing import Any

import httpx
from pydantic import BaseModel, ConfigDict, TypeAdapter, ValidationError
from pydantic_core import to_jsonable_python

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


BOOK_LIST = TypeAdapter(list[Book])


def backend_url() -> str:
    return os.getenv("BACKEND_URL", DEFAULT_BACKEND_URL).rstrip("/")


def make_client() -> httpx.Client:
    # One place to build the client, so tests can swap in a fake transport
    return httpx.Client(base_url=backend_url(), timeout=TIMEOUT)


def send(
    method: str, path: str, *, params: dict[str, Any] | None = None, body: Any = None
) -> httpx.Response:
    """One request; every failure that is not a usable reply becomes an ApiError."""
    json = None if body is None else to_jsonable_python(body)  # dates -> "2026-01-17"
    try:
        with make_client() as client:
            response = client.request(method, path, params=params, json=json)
    except httpx.TransportError as exc:  # refused, timed out, DNS, dropped
        raise BackendUnavailable(str(exc)) from exc
    if response.is_success:
        return response
    if response.status_code == httpx.codes.UNPROCESSABLE_ENTITY:
        raise InvalidInput(field_errors(response))
    if response.status_code == httpx.codes.CONFLICT:
        raise Conflict(detail(response))
    if response.status_code == httpx.codes.NOT_FOUND:
        raise NotFound(detail(response))
    raise ApiError(f"{method} {path} returned {response.status_code}")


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
        raise BadResponse(f"{response.request.url.path} did not return JSON") from exc


def get_json(path: str, params: dict[str, Any] | None = None) -> Any:
    return json_of(send("GET", path, params=params))


def to_book(response: httpx.Response) -> Book:
    try:
        return Book.model_validate(json_of(response))
    except ValidationError as exc:
        raise BadResponse(f"not a book: {exc}") from exc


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


def create_book(book: dict[str, Any]) -> Book:
    """POST a new book; returns it as saved, with its id."""
    return to_book(send("POST", "/books", body=book))


def update_book(book_id: int, changes: dict[str, Any]) -> Book:
    """PATCH only the changed fields; None clears a field."""
    return to_book(send("PATCH", f"/books/{book_id}", body=changes))


def delete_book(book_id: int) -> None:
    send("DELETE", f"/books/{book_id}")
