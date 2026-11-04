from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from typing import Annotated, Any

from fastapi import Depends, FastAPI, HTTPException, Query, status
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError

from app.schemas import BookCreate, BookPublic, BookStatus, BookUpdate


@dataclass
class BookStore:
    """A dict standing in for a database. Restart the server: data is gone."""

    rows: dict[int, BookPublic] = field(default_factory=dict)
    last_id: int = 0


store = BookStore()


def get_store() -> BookStore:
    return store  # tests swap in a fresh store via app.dependency_overrides


StoreDep = Annotated[BookStore, Depends(get_store)]

app = FastAPI(title="BookNest API")


def get_or_404(store: BookStore, book_id: int) -> BookPublic:
    if book_id not in store.rows:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Book not found")
    return store.rows[book_id]


def same_name(a: str | None, b: str | None) -> bool:
    return a is not None and b is not None and a.casefold() == b.casefold()


def check_series_slot(store: BookStore, book: BookCreate, book_id: int | None) -> None:
    """Two books cannot hold the same position in the same series."""
    if book.series_position is None:
        return
    for other in store.rows.values():
        if (
            other.id != book_id
            and same_name(other.series_name, book.series_name)
            and other.series_position == book.series_position
        ):
            raise HTTPException(
                status.HTTP_409_CONFLICT,
                detail=f"Position {book.series_position} in series "
                f"'{other.series_name}' is already taken",
            )


def fill_dates(data: dict[str, Any], old_status: BookStatus | None) -> None:
    """Set today's date when a book starts or finishes; a date sent explicitly wins.

    A new `finished` book gets no date: it is usually a past read.
    """
    new_status = data["status"]
    if new_status == old_status:
        return
    if new_status == BookStatus.READING and data.get("started_at") is None:
        data["started_at"] = date.today()
    if (
        new_status == BookStatus.FINISHED
        and old_status is not None
        and data.get("finished_at") is None
    ):
        data["finished_at"] = date.today()


def build_book(data: dict[str, Any], old_status: BookStatus | None) -> BookCreate:
    """Fill dates, then run every rule on the complete book."""
    fill_dates(data, old_status)
    try:
        return BookCreate.model_validate(data)
    except ValidationError as exc:
        errors = exc.errors(include_url=False, include_context=False)
        raise RequestValidationError(
            [{**err, "loc": ("body", *err["loc"])} for err in errors]
        ) from exc


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/books", status_code=status.HTTP_201_CREATED)
def create_book(body: BookCreate, store: StoreDep) -> BookPublic:
    book = build_book(body.model_dump(), old_status=None)
    check_series_slot(store, book, book_id=None)
    now = datetime.now(UTC)
    store.last_id += 1
    public = BookPublic(
        **book.model_dump(), id=store.last_id, created_at=now, updated_at=now
    )
    store.rows[public.id] = public
    return public


@app.get("/books")
def list_books(
    store: StoreDep,
    book_status: Annotated[BookStatus | None, Query(alias="status")] = None,
    author: Annotated[str | None, Query(max_length=120)] = None,
    series_name: Annotated[str | None, Query(max_length=120)] = None,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
) -> list[BookPublic]:
    books = [
        book
        for book in store.rows.values()
        if (book_status is None or book.status == book_status)
        and (author is None or same_name(book.author, author))
        and (series_name is None or same_name(book.series_name, series_name))
    ]
    return books[offset : offset + limit]


@app.get("/books/{book_id}")
def get_book(book_id: int, store: StoreDep) -> BookPublic:
    return get_or_404(store, book_id)


@app.patch("/books/{book_id}")
def update_book(book_id: int, body: BookUpdate, store: StoreDep) -> BookPublic:
    current = get_or_404(store, book_id)
    # Only fields the client sent; null on an optional field clears it.
    changes = body.model_dump(exclude_unset=True)
    data = current.model_dump(include=set(BookCreate.model_fields)) | changes
    book = build_book(data, old_status=current.status)
    check_series_slot(store, book, book_id)
    store.rows[book_id] = BookPublic(
        **book.model_dump(),
        id=book_id,
        created_at=current.created_at,
        updated_at=datetime.now(UTC),
    )
    return store.rows[book_id]


@app.delete("/books/{book_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_book(book_id: int, store: StoreDep) -> None:
    get_or_404(store, book_id)
    del store.rows[book_id]
