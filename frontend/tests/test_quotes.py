# Testing strategy for quotes.py (no Streamlit).
#   lists:    both languages | every quote has words and a name | no duplicates
#             | the home quote is Paul Éluard's, word for word
#   next:     never the same as the one just shown | a single quote still works
#   per page: the same quote while on one page | a new one on another page or
#             language | a new session starts with one | a stale index is safe
import random

import quotes
from quotes import HOME_QUOTE, QUOTES, Quote, next_quote, quote_for_page


def test_every_quote_has_words_and_a_name():
    for lang in ("he", "en"):
        assert len(QUOTES[lang]) >= 5
        assert len(set(QUOTES[lang])) == len(QUOTES[lang])
        for quote in (*QUOTES[lang], HOME_QUOTE[lang]):
            assert quote.text.strip() and quote.who.strip()


def test_home_quote_is_eluard_word_for_word():
    assert HOME_QUOTE["he"] == Quote(
        "לקט הספרים הטוב ביותר הוא זה שאדם אוסף בעצמו.", "פול אלואר"
    )


def test_next_quote_is_never_the_one_just_shown():
    rng = random.Random(1)
    for previous in range(len(QUOTES["he"])):
        assert next_quote("he", previous, rng) != previous


def test_next_quote_with_a_single_quote(monkeypatch):
    monkeypatch.setitem(QUOTES, "en", (Quote("Only one.", "Someone"),))

    assert next_quote("en", 0, random.Random(1)) == 0


def test_same_page_keeps_its_quote():
    state: dict[str, object] = {}
    rng = random.Random(3)

    first = quote_for_page(state, "he", "home", rng)

    assert all(quote_for_page(state, "he", "home", rng) == first for _ in range(5))


def test_another_page_or_language_brings_a_new_quote():
    state: dict[str, object] = {}
    rng = random.Random(3)
    home = quote_for_page(state, "he", "home", rng)

    series = quote_for_page(state, "he", "series", rng)
    english = quote_for_page(state, "en", "series", rng)

    assert series != home
    assert english in QUOTES["en"]


def test_a_stale_index_is_safe(monkeypatch):
    state = {"quote_index": 99, "quote_seen": ("home", "he")}
    monkeypatch.setattr(quotes, "QUOTES", {**QUOTES})

    quote = quote_for_page(state, "en", "home", random.Random(1))

    assert quote in QUOTES["en"]
