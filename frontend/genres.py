"""The genres a book can have: a fixed list, each shown in the site's language.

A book stores the genre's code ("fantasy"), never the words, so one library
in two languages counts "Fantasy" and "פנטזיה" as one genre. Books saved
before the list existed hold free text: a known one ("Fantasy", "פנטזיה") is
read as its code; any other is kept and shown as it was written.
No Streamlit and no HTTP here, so it is easy to test.
"""

from i18n import Lang

# In the order the list shows them; "other" stays last
GENRES: dict[str, dict[Lang, str]] = {
    "fantasy": {"he": "פנטזיה", "en": "Fantasy"},
    "science_fiction": {"he": "מדע בדיוני", "en": "Science fiction"},
    "novel": {"he": "רומן", "en": "Novel"},
    "thriller": {"he": "מתח ופשע", "en": "Thriller and crime"},
    "romance": {"he": "רומנטיקה", "en": "Romance"},
    "historical": {"he": "היסטורי", "en": "Historical"},
    "young_adult": {"he": "נוער", "en": "Young adult"},
    "children": {"he": "ילדים", "en": "Children"},
    "biography": {"he": "ביוגרפיה", "en": "Biography"},
    "nonfiction": {"he": "עיון", "en": "Non-fiction"},
    "poetry": {"he": "שירה", "en": "Poetry"},
    "comics": {"he": "קומיקס", "en": "Comics"},
    "horror": {"he": "אימה", "en": "Horror"},
    "other": {"he": "אחר", "en": "Other"},
}

# Free text from before the list -> its code (compared in lower case)
ALIASES: dict[str, str] = {
    label.lower(): code for code, labels in GENRES.items() for label in labels.values()
} | {
    "sci-fi": "science_fiction",
    "scifi": "science_fiction",
    'מד"ב': "science_fiction",
    "thriller": "thriller",
    "crime": "thriller",
    "mystery": "thriller",
    "מתח": "thriller",
    "ya": "young_adult",
    "non fiction": "nonfiction",
    "nonfiction": "nonfiction",
}


def genre_code(value: str | None) -> str | None:
    """The code of a stored genre: itself when it is a code, the code of a known
    free text, or the free text as it was (an unknown genre is never lost)."""
    if value is None or not value.strip():
        return None
    value = value.strip()
    if value in GENRES:
        return value
    return ALIASES.get(value.lower(), value)


def genre_options(current: str | None) -> list[str]:
    """What the genre list offers: every code, and a book's own free text
    when it is not one of them, so editing the book does not lose it."""
    code = genre_code(current)
    extra = [code] if code is not None and code not in GENRES else []
    return [*GENRES, *extra]


def genre_label(value: str | None, lang: Lang) -> str | None:
    """A stored genre in the site's language; free text stays as written."""
    code = genre_code(value)
    if code is None:
        return None
    return GENRES[code][lang] if code in GENRES else code
