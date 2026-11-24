# Testing strategy for i18n.py.
#   texts:    every key in both languages | placeholders the same in both
#   statuses: every status has a label in both languages
#   t():      fills placeholders | an unknown key fails loudly
from string import Formatter

import pytest

from api import Status
from i18n import LANGUAGES, STATUS_LABELS, TEXTS, t


def placeholders(text):
    return {name for _, name, _, _ in Formatter().parse(text) if name}


@pytest.mark.parametrize("key", list(TEXTS))
def test_every_text_has_both_languages(key):
    assert set(TEXTS[key]) == set(LANGUAGES)
    assert all(TEXTS[key][lang].strip() for lang in LANGUAGES)


@pytest.mark.parametrize("key", list(TEXTS))
def test_placeholders_match_across_languages(key):
    he, en = (placeholders(TEXTS[key][lang]) for lang in ("he", "en"))
    assert he == en


def test_every_status_has_a_label_in_both_languages():
    for lang in LANGUAGES:
        assert set(STATUS_LABELS[lang]) == set(Status)


def test_t_fills_placeholders():
    assert t("filter.count", "en", shown=1, total=3) == "Showing 1 of 3 books"
    assert t("filter.count", "he", shown=1, total=3) == "מוצגים 1 מתוך 3 ספרים"


def test_unknown_key_fails_loudly():
    with pytest.raises(KeyError):
        t("no.such.key", "he")
