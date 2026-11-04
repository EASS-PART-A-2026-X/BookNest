from datetime import UTC, datetime
from typing import Any

from sqlmodel import Session, select

from app.models import Book
from app.schemas import BookCreate

# Real titles, synthetic reading data. Chosen to cover every status, two series
# (read, current, missing, unreleased) and one favorite author.
SEED: list[dict[str, Any]] = [
    {
        "title": "Mistborn: The Final Empire",
        "author": "Brandon Sanderson",
        "genre": "Fantasy",
        "status": "finished",
        "rating": 5,
        "review": "A heist story with a magic system that plays fair.",
        "started_at": "2026-01-03",
        "finished_at": "2026-01-17",
        "series_name": "Mistborn",
        "series_position": 1,
    },
    {
        "title": "The Well of Ascension",
        "author": "Brandon Sanderson",
        "genre": "Fantasy",
        "status": "reading",
        "started_at": "2026-10-20",
        "series_name": "Mistborn",
        "series_position": 2,
    },
    {
        "title": "The Hero of Ages",
        "author": "Brandon Sanderson",
        "genre": "Fantasy",
        "status": "want_to_read",
        "series_name": "Mistborn",
        "series_position": 3,
    },
    {
        "title": "Elantris",
        "author": "Brandon Sanderson",
        "genre": "Fantasy",
        "status": "finished",
        "rating": 4,
        "finished_at": "2025-08-30",
    },
    {
        "title": "The Name of the Wind",
        "author": "Patrick Rothfuss",
        "genre": "Fantasy",
        "status": "finished",
        "rating": 3,
        "review": "Beautiful prose, slow middle.",
        "started_at": "2025-03-01",
        "finished_at": "2025-03-20",
        "series_name": "The Kingkiller Chronicle",
        "series_position": 1,
    },
    {
        "title": "The Doors of Stone",
        "author": "Patrick Rothfuss",
        "genre": "Fantasy",
        "status": "unreleased",
        "series_name": "The Kingkiller Chronicle",
        "series_position": 3,
    },
]


def seed_if_empty(session: Session) -> int:
    """Insert the demo books only when the table is empty. Returns books added."""
    if session.exec(select(Book).limit(1)).first() is not None:
        return 0
    now = datetime.now(UTC)
    # Seeds are input too: every row passes the same rules as a POST body
    books = [
        Book.model_validate(
            BookCreate.model_validate(row).model_dump()
            | {"created_at": now, "updated_at": now}
        )
        for row in SEED
    ]
    session.add_all(books)
    session.commit()
    return len(books)
