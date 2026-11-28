from datetime import UTC, datetime
from typing import Any

from sqlmodel import Session, select

from app.covers import COVER_URL
from app.models import Book
from app.schemas import BookCreate

# Real titles, synthetic reading data. Chosen to cover every status, two series
# (read, current, missing, unreleased) and one favorite author.
# English (no "language" key: English is the default).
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

# Open Library covers of the six books, in the same order (found once, so a seed
# needs no network). "The Doors of Stone" is not out and has none.
SEED_COVER_IDS = [14658160, 14658341, 14658094, 14658083, 11480483, None]
for row, cover_id in zip(SEED, SEED_COVER_IDS, strict=True):
    if cover_id is not None:
        row["cover_url"] = COVER_URL.format(cover_id=cover_id)


def seed_if_empty(session: Session) -> int:
    """Insert the demo books, but only into an empty library: one with any book,
    in any language, is left alone. Returns how many books were added."""
    if session.exec(select(Book).limit(1)).first() is not None:
        return 0
    now = datetime.now(UTC)
    # Seeds are input too: every row passes the same rules as a POST body
    session.add_all(
        Book.model_validate(
            BookCreate.model_validate(row).model_dump()
            | {"created_at": now, "updated_at": now}
        )
        for row in SEED
    )
    session.commit()
    return len(SEED)
