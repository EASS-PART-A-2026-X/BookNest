from datetime import UTC, datetime
from typing import Any

from sqlmodel import Session, select

from app.covers import COVER_URL
from app.models import Book
from app.schemas import BookCreate, BookLanguage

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


# The same six books, as published in Hebrew by Opus (titles, series and the
# author spellings on their covers). Two have no Hebrew edition: "אלנטריס" is a
# transliteration and "דלתות האבן" (not out yet) a literal translation.
SEED_HE: list[dict[str, Any]] = [
    {
        "title": "האימפריה האחרונה",
        "author": "ברנדון סנדרסון",
        "genre": "פנטזיה",
        "status": "finished",
        "rating": 5,
        "review": "סיפור שוד עם מערכת קסם שמשחקת הוגן.",
        "started_at": "2026-01-03",
        "finished_at": "2026-01-17",
        "series_name": "הערפילאים",
        "series_position": 1,
        "language": "he",
    },
    {
        "title": "באר האלוהות",
        "author": "ברנדון סנדרסון",
        "genre": "פנטזיה",
        "status": "reading",
        "started_at": "2026-10-20",
        "series_name": "הערפילאים",
        "series_position": 2,
        "language": "he",
    },
    {
        "title": "גיבור העידנים",
        "author": "ברנדון סנדרסון",
        "genre": "פנטזיה",
        "status": "want_to_read",
        "series_name": "הערפילאים",
        "series_position": 3,
        "language": "he",
    },
    {
        "title": "אלנטריס",
        "author": "ברנדון סנדרסון",
        "genre": "פנטזיה",
        "status": "finished",
        "rating": 4,
        "finished_at": "2025-08-30",
        "language": "he",
    },
    {
        "title": "שם הרוח",
        "author": "פטריק רותפס",
        "genre": "פנטזיה",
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
        "genre": "פנטזיה",
        "status": "unreleased",
        "series_name": "רשומות קוטל המלך",
        "series_position": 3,
        "language": "he",
    },
]

# Open Library covers of the six books, in the same order (found once, so a seed
# needs no network). "The Doors of Stone" is not out and has none. The Hebrew
# books use the original edition's cover: Open Library has no Hebrew ones, and
# the user can paste the Hebrew cover's link in the form.
SEED_COVER_IDS = [14658160, 14658341, 14658094, 14658083, 11480483, None]
for rows in (SEED, SEED_HE):
    for row, cover_id in zip(rows, SEED_COVER_IDS, strict=True):
        if cover_id is not None:
            row["cover_url"] = COVER_URL.format(cover_id=cover_id)

DEMO_BOOKS = {BookLanguage.EN: SEED, BookLanguage.HE: SEED_HE}


def seed_if_empty(session: Session) -> int:
    """Insert each language's demo books, but only into a language that has no
    books yet: a library someone already uses in that language is left alone.
    Returns how many books were added."""
    now = datetime.now(UTC)
    added = 0
    for language, rows in DEMO_BOOKS.items():
        in_use = select(Book).where(Book.language == language).limit(1)
        if session.exec(in_use).first() is not None:
            continue
        # Seeds are input too: every row passes the same rules as a POST body
        session.add_all(
            Book.model_validate(
                BookCreate.model_validate(row).model_dump()
                | {"created_at": now, "updated_at": now}
            )
            for row in rows
        )
        added += len(rows)
    session.commit()
    return added
