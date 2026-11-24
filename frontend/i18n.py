"""Every word the site shows, in Hebrew and English. No Streamlit and no HTTP here.

To add a text: add one key with both languages; test_i18n.py fails if one is missing.
"""

from typing import Literal

from api import Status

Lang = Literal["he", "en"]
LANGUAGES: tuple[Lang, ...] = ("he", "en")  # the first is the default
DEFAULT_LANG: Lang = "he"
LANGUAGE_NAMES: dict[Lang, str] = {"he": "עברית", "en": "English"}

# Hebrew is read right to left. Injected only on Hebrew pages.
# The table is drawn on a canvas that does not flip, so it stays left to right
# and the page puts its columns in reverse order instead.
RTL_STYLE = """<style>
.stMain, .stSidebar { direction: rtl; }
.stMain [data-testid="stDataFrame"] { direction: ltr; }
</style>"""

TEXTS: dict[str, dict[Lang, str]] = {
    "language.label": {"he": "שפה", "en": "Language"},
    "nav.library": {"he": "הספרייה", "en": "Library"},
    "library.title": {"he": "הספרייה שלי", "en": "My library"},
    "library.loading": {"he": "טוען את הספרים שלך…", "en": "Loading your books…"},
    "library.refresh": {"he": "רענון", "en": "Refresh"},
    "error.unavailable.title": {
        "he": "אין חיבור לשרת של BookNest",
        "en": "Can't reach the BookNest server",
    },
    "error.unavailable.body": {
        "he": "אין תשובה מ-{url}. אחרי זמן בלי ביקורים השרת נרדם, וההתעוררות "
        "לוקחת עד דקה: חכו רגע ולחצו **רענון**. מריצים את האתר בעצמכם? "
        "בדקו שהשרת (backend) פועל.",
        "en": "No reply from {url}. After a quiet spell the server sleeps and needs "
        "up to a minute to wake up: wait a moment, then press **Refresh**. "
        "Running it yourself? Check that the backend is running.",
    },
    "error.server.title": {
        "he": "משהו השתבש בשרת",
        "en": "Something went wrong on the server",
    },
    "error.server.body": {
        "he": "השרת שלח תשובה שהעמוד לא יכול להשתמש בה. נסו **רענון** בעוד רגע; "
        "אם זה חוזר, בדקו את הלוג של השרת.",
        "en": "The server sent an answer this page could not use. Try **Refresh** "
        "in a moment; if it keeps happening, check the backend log.",
    },
    "empty.title": {"he": "אין עדיין ספרים בעברית", "en": "No books yet"},
    "empty.body": {
        "he": "הספרייה בעברית ריקה. אפשר לעבור ל-**English** למעלה, או להפעיל את "
        "השרת עם `SEED_DEMO_DATA=1` כדי לנסות את BookNest עם שישה ספרי דוגמה.",
        "en": "Your library is empty. To try BookNest with six demo books, start "
        "the backend with `SEED_DEMO_DATA=1`.",
    },
    "filter.search": {"he": "חיפוש", "en": "Search"},
    "filter.search.placeholder": {
        "he": "שם הספר, הסופר או הסדרה",
        "en": "Title, author or series",
    },
    "filter.status": {"he": "סטטוס", "en": "Status"},
    "filter.count": {
        "he": "מוצגים {shown} מתוך {total} ספרים",
        "en": "Showing {shown} of {total} books",
    },
    "nomatch.title": {"he": "אין תוצאות", "en": "No matches"},
    "nomatch.body": {
        "he": "אף ספר לא מתאים לחיפוש ולסטטוס. נקו את תיבת החיפוש או את כפתורי "
        "הסטטוס כדי לראות את כל הספרים.",
        "en": "No book matches this search and status. Clear the search box or the "
        "status buttons to see every book.",
    },
    "column.title": {"he": "שם הספר", "en": "Title"},
    "column.author": {"he": "סופר", "en": "Author"},
    "column.status": {"he": "סטטוס", "en": "Status"},
    "column.rating": {"he": "דירוג", "en": "Rating"},
    "column.series": {"he": "סדרה", "en": "Series"},
    "column.finished": {"he": "סיום", "en": "Finished"},
    "date.format": {"he": "DD/MM/YYYY", "en": "D MMM YYYY"},
}

STATUS_LABELS: dict[Lang, dict[Status, str]] = {
    "he": {
        Status.READING: "בקריאה",
        Status.FINISHED: "נקרא",
        Status.WANT_TO_READ: "רוצה לקרוא",
        Status.UNRELEASED: "טרם יצא",
    },
    "en": {
        Status.READING: "Reading",
        Status.FINISHED: "Finished",
        Status.WANT_TO_READ: "Want to read",
        Status.UNRELEASED: "Unreleased",
    },
}


def t(key: str, lang: Lang, **values: object) -> str:
    """The text for `key` in `lang`, with {placeholders} filled in.

    An unknown key raises KeyError, so a typo fails a test instead of
    showing an empty label."""
    text = TEXTS[key][lang]
    return text.format(**values) if values else text
