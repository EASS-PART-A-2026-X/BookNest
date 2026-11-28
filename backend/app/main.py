import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, date, datetime
from typing import Annotated, Any

from fastapi import FastAPI, HTTPException, Query, status
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError
from sqlmodel import Session, col, func, select

from app import covers, db
from app.authors import rank_authors
from app.models import Book
from app.schemas import (
    AuthorStats,
    BookCreate,
    BookLanguage,
    BookPublic,
    BookStatus,
    BookUpdate,
    CoverChoice,
    CoverSearch,
    SeriesDetail,
    SeriesSummary,
)
from app.seed import seed_if_empty
from app.series import build_series


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    db.create_db_and_tables()
    # Demo books only when asked for, so a real library never gets them mixed in
    if os.getenv("SEED_DEMO_DATA") == "1":
        with Session(db.engine) as session:
            seed_if_empty(session)
    yield
    db.engine.dispose()


app = FastAPI(title="BookNest API", lifespan=lifespan)


def to_public(book: Book) -> BookPublic:
    return BookPublic.model_validate(book.model_dump())


def save(session: Session, book: Book) -> BookPublic:
    session.add(book)
    session.commit()
    session.refresh(book)  # answer with what the database holds
    return to_public(book)


def get_or_404(session: Session, book_id: int) -> Book:
    book = session.get(Book, book_id)
    if book is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Book not found")
    return book


def same_name(column: Any, value: str) -> Any:
    """Case-insensitive match, done by the database."""
    return func.lower(column) == value.lower()


def check_series_slot(session: Session, book: BookCreate, book_id: int | None) -> None:
    """Two books cannot hold the same position in the same series (in any
    language: the site shows one library for both)."""
    if book.series_name is None or book.series_position is None:
        return
    query = select(Book).where(
        same_name(Book.series_name, book.series_name),
        Book.series_position == book.series_position,
        Book.id != book_id,
    )
    other = session.exec(query).first()
    if other is not None:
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


# Optional on every list: ?language=he shows Hebrew books only; unset shows all
LanguageQuery = Annotated[BookLanguage | None, Query()]


def in_language(query: Any, language: BookLanguage | None) -> Any:
    return query if language is None else query.where(Book.language == language)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/books", status_code=status.HTTP_201_CREATED)
def create_book(body: BookCreate, session: db.SessionDep) -> BookPublic:
    book = build_book(body.model_dump(), old_status=None)
    check_series_slot(session, book, book_id=None)
    # No cover sent: look for one. Nothing found still saves the book
    if book.cover_url is None and covers.lookup_enabled():
        found = covers.find_cover(book.title, book.author)
        book = book.model_copy(update={"cover_url": found})
    now = datetime.now(UTC)
    row = Book.model_validate(
        book.model_dump() | {"created_at": now, "updated_at": now}
    )
    return save(session, row)


@app.get("/books")
def list_books(
    session: db.SessionDep,
    book_status: Annotated[BookStatus | None, Query(alias="status")] = None,
    author: Annotated[str | None, Query(max_length=120)] = None,
    series_name: Annotated[str | None, Query(max_length=120)] = None,
    language: LanguageQuery = None,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
) -> list[BookPublic]:
    query = in_language(select(Book), language)
    if book_status is not None:
        query = query.where(Book.status == book_status)
    if author is not None:
        query = query.where(same_name(Book.author, author))
    if series_name is not None:
        query = query.where(same_name(Book.series_name, series_name))
    query = query.order_by(col(Book.id)).offset(offset).limit(limit)
    return [to_public(book) for book in session.exec(query).all()]


@app.get("/books/{book_id}")
def get_book(book_id: int, session: db.SessionDep) -> BookPublic:
    return to_public(get_or_404(session, book_id))


@app.patch("/books/{book_id}")
def update_book(book_id: int, body: BookUpdate, session: db.SessionDep) -> BookPublic:
    row = get_or_404(session, book_id)
    # Only fields the client sent; null on an optional field clears it.
    changes = body.model_dump(exclude_unset=True)
    data = row.model_dump(include=set(BookCreate.model_fields)) | changes
    book = build_book(data, old_status=BookStatus(row.status))
    check_series_slot(session, book, book_id)
    row.sqlmodel_update(book.model_dump() | {"updated_at": datetime.now(UTC)})
    return save(session, row)


@app.get("/covers")
def search_covers(
    q: Annotated[str, Query(min_length=1, max_length=200)],
) -> list[CoverChoice]:
    """Covers to choose from for a free-text search, Google Books first, then
    Open Library. Saves nothing: the site saves the chosen one with a PATCH."""
    return [CoverChoice(**option._asdict()) for option in covers.search_options(q)]


@app.post("/books/find-covers")
def find_missing_covers(session: db.SessionDep) -> CoverSearch:
    """Look for a cover for every book that has none, and keep each one found.
    Books that already have a cover are left as they are."""
    rows = session.exec(select(Book).where(col(Book.cover_url).is_(None))).all()
    found = 0
    for row in rows:
        cover = covers.find_cover(row.title, row.author)
        if cover is not None:
            row.sqlmodel_update({"cover_url": cover, "updated_at": datetime.now(UTC)})
            session.add(row)
            found += 1
    session.commit()
    return CoverSearch(checked=len(rows), found=found)


@app.post("/books/{book_id}/find-cover")
def find_book_cover(book_id: int, session: db.SessionDep) -> BookPublic:
    """Look for the book's cover again (Google Books, then Open Library) and
    keep it if found.
    Nothing found leaves the book as it was (with any cover it had): the reply
    is the book either way, and the caller compares cover_url."""
    row = get_or_404(session, book_id)
    found = covers.find_cover(row.title, row.author)
    if found is None:
        return to_public(row)
    row.sqlmodel_update({"cover_url": found, "updated_at": datetime.now(UTC)})
    return save(session, row)


@app.delete("/books/{book_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_book(book_id: int, session: db.SessionDep) -> None:
    session.delete(get_or_404(session, book_id))
    session.commit()


@app.get("/series")
def list_series(
    session: db.SessionDep, language: LanguageQuery = None
) -> list[SeriesSummary]:
    query = select(Book).where(col(Book.series_name).is_not(None))
    rows = session.exec(in_language(query, language)).all()
    groups: dict[str, list[BookPublic]] = {}
    for row in rows:  # one series per name, in any letter case or language
        assert row.series_name is not None  # the query keeps series books only
        key = row.series_name.lower()
        groups.setdefault(key, []).append(to_public(row))
    # The declared return type is the summary, so FastAPI sends only its fields
    # and leaves out the full book lists of every series
    return [build_series(books) for _, books in sorted(groups.items())]


@app.get("/series/{name}")
def get_series(
    name: str, session: db.SessionDep, language: LanguageQuery = None
) -> SeriesDetail:
    query = select(Book).where(same_name(Book.series_name, name))
    rows = session.exec(in_language(query, language)).all()
    if not rows:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Series not found")
    return build_series([to_public(row) for row in rows])


@app.get("/authors")
def list_authors(
    session: db.SessionDep, language: LanguageQuery = None
) -> list[AuthorStats]:
    query = select(Book).where(Book.status == BookStatus.FINISHED)
    books = session.exec(in_language(query, language)).all()
    return rank_authors([to_public(book) for book in books])
