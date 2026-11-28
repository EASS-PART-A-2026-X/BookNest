"""Real quotes about books and reading, for the menu and the home page.

Every quote is copied exactly from Wikiquote (he.wikiquote.org: the pages ספר,
קריאה and פול אלואר; en.wikiquote.org: Books and Reading), with the name the
page gives. Do not edit a quote's words: add or remove whole quotes only.

The menu shows one at a time. A new one comes with each visit (a refresh) and
each move to another page; clicks inside a page keep it, so it never flickers.
No Streamlit and no HTTP here, so it is easy to test.
"""

import random
from collections.abc import MutableMapping
from typing import Any, NamedTuple

from i18n import Lang


class Quote(NamedTuple):
    text: str
    who: str


# The line above the title of the home page
HOME_QUOTE: dict[Lang, Quote] = {
    "he": Quote("לקט הספרים הטוב ביותר הוא זה שאדם אוסף בעצמו.", "פול אלואר"),
    "en": Quote(
        "I have always imagined Paradise as a kind of library.", "Jorge Luis Borges"
    ),
}

QUOTES: dict[Lang, tuple[Quote, ...]] = {
    "he": (
        Quote(
            "ספר טוב הוא תמצית דם החיים של רוח נעלה, שנחנטה והיא נשמרת לחיים "
            "שאחרי החיים.",
            "ג'ון מילטון",
        ),
        Quote(
            "קריאתם של ספרים טובים כמוה כשיחה עם הכנים באנשים שחיו לפני מאות שנים.",
            "רנה דקארט",
        ),
        Quote(
            "אהבתי ספרים כל חיי. הם שימשו עבורי חלונות ודלתות לעולם הגדול.",
            "קורנליה פונקה",
        ),
        Quote(
            "אם תאכל שלוש ארוחות ביום תהיה שמן. אם תקרא שלושה ספרים ביום תהיה חכם.",
            "שמעון פרס",
        ),
        Quote("בזמן שעולמו של אדם חשוך בעדו, קורא בספר ורואה עולם אחר.", 'ש"י עגנון'),
        Quote("ספרים הם כמו מראות: רואים בהם רק מה שיש בפנים.", "קרלוס רואיס סאפון"),
        Quote("ספר טוב הוא זה הזורע סימני שאלה בשפע.", "ז'אן קוקטו"),
        Quote("ספרים נוצרו כדי שיקראו בהם שוב ושוב.", "אייזק אסימוב"),
        Quote("לקרוא זה לנסוע בזמן.", "קרל סייגן"),
        Quote("קריאה היא צורה של ידידות.", "מרסל פרוסט"),
        Quote("מה שחשוב איננו לקרוא, אלא לקרוא שוב ושוב.", "חורחה לואיס בורחס"),
    ),
    "en": (
        Quote(
            "Reading maketh a full man, conference a ready man, and writing an "
            "exact man.",
            "Francis Bacon",
        ),
        Quote(
            "Master books, but do not let them master you. Read to live, not live "
            "to read.",
            "Edward Bulwer-Lytton",
        ),
        Quote(
            '"There is no book so bad," said the bachelor, "but something good may '
            'be found in it."',
            "Miguel de Cervantes",
        ),
        Quote(
            "Reading is going toward something that is about to be, and no one yet "
            "knows what it will be.",
            "Italo Calvino",
        ),
        Quote(
            "Reading is the way out of ignorance, and the road to achievement.",
            "Ben Carson",
        ),
        Quote("We read to know that we are not alone.", "William Nicholson"),
        Quote(
            "A reader lives a thousand lives before he dies... The man who never "
            "reads lives only one.",
            "George R. R. Martin",
        ),
        Quote("Reading one book is like eating one potato chip.", "Diane Duane"),
        Quote("When we read, we interpret.", "Philip Nel"),
    ),
}


def next_quote(lang: Lang, previous: int | None, rng: random.Random) -> int:
    """The index of the quote to show next: a random one, never the same as the
    one just shown (when there is more than one)."""
    count = len(QUOTES[lang])
    choices = [i for i in range(count) if i != previous] or [0]
    return rng.choice(choices)


def quote_for_page(
    state: MutableMapping[Any, Any], lang: Lang, page: str, rng: random.Random
) -> Quote:
    """The quote for this page view. `state` is the visitor's session state:
    a new quote when the page or the language changed since the last run, the
    same one otherwise. A new session (a refresh) starts with a new one."""
    seen = (page, lang)
    index = state.get("quote_index")
    if state.get("quote_seen") != seen or not isinstance(index, int):
        previous = index if isinstance(index, int) else None
        if previous is not None and previous >= len(QUOTES[lang]):
            previous = None
        index = next_quote(lang, previous, rng)
        state["quote_index"] = index
        state["quote_seen"] = seen
    return QUOTES[lang][index]
