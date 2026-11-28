from datetime import UTC, datetime
from typing import Any

from sqlmodel import Session, select

from app.covers import COVER_URL
from app.models import Book
from app.schemas import BookCreate

# Real titles, synthetic reading data: six different books, three in English
# and three in Hebrew (as published by Opus; "דלתות האבן" is not out yet).
# Together they cover every status, two series (read, current, missing,
# unreleased; one of them with books in both languages) and a favorite author.
# English is the default language: no "language" key.
SEED: list[dict[str, Any]] = [
    {
        "title": "Mistborn: The Final Empire",
        "author": "Brandon Sanderson",
        "genre": "fantasy",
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
        "genre": "fantasy",
        "status": "reading",
        "started_at": "2026-10-20",
        "series_name": "Mistborn",
        "series_position": 2,
    },
    {
        "title": "Elantris",
        "author": "Brandon Sanderson",
        "genre": "fantasy",
        "status": "finished",
        "rating": 4,
        "finished_at": "2025-08-30",
    },
    {
        "title": "גיבור העידנים",
        "author": "ברנדון סנדרסון",
        "genre": "fantasy",
        "status": "want_to_read",
        # one library: a Hebrew book joins the series by its name
        "series_name": "Mistborn",
        "series_position": 3,
        "language": "he",
    },
    {
        "title": "שם הרוח",
        "author": "פטריק רותפס",
        "genre": "fantasy",
        "status": "finished",
        "rating": 3,
        "review": "פרוזה יפהפייה, אמצע איטי.",
        "started_at": "2025-03-01",
        "finished_at": "2025-03-20",
        "series_name": "רשומות קוטל המלך",
        "series_position": 1,
        "language": "he",
    },
    {
        "title": "דלתות האבן",
        "author": "פטריק רותפס",
        "genre": "fantasy",
        "status": "unreleased",
        "series_name": "רשומות קוטל המלך",
        "series_position": 3,
        "language": "he",
    },
]

# Open Library covers of the six books, in the same order (found once, so a seed
# needs no network). The Hebrew books show the original edition's cover: Open
# Library has no Hebrew ones. "דלתות האבן" is not out and has none.
SEED_COVER_IDS = [14658160, 14658341, 14658083, 14658094, 11480483, None]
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
