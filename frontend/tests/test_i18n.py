# Testing strategy for i18n.py.
#   texts:    every key in both languages | placeholders the same in both
#   statuses: every status has a label in both languages
#   t():      fills placeholders | an unknown key fails loudly
#   Hebrew:   the menu's open and close arrows point the way it moves, and
#             the open button stands on the right
from string import Formatter

import pytest

from api import Status
from i18n import LANGUAGES, RTL_STYLE, STATUS_LABELS, TEXTS, t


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


def test_hebrew_popups_are_right_to_left():
    # Lists, calendars, tooltips and windows open outside .stMain, in holders
    # right under the page body; the Hebrew style must reach them as well
    assert "body > div:not(#root) *" in RTL_STYLE
    assert '[data-testid="stDateInputCalendar"]' in RTL_STYLE


def test_hebrew_menu_arrows_point_the_way_the_menu_moves():
    # the menu stands on the right in Hebrew: close points right, open left
    for button in ("stSidebarCollapseButton", "stExpandSidebarButton"):
        assert f'[data-testid="{button}"] [data-testid="stIconMaterial"]' in RTL_STYLE
    assert "transform: scaleX(-1); }" in RTL_STYLE
    # ...and the button that opens it stands on the right, where it opens
    assert '[data-testid="stHeader"] { direction: rtl; }' in RTL_STYLE


def test_rtl_style_survives_the_html_sanitizer():
    # st.html cleans its input: a tag-like word such as "<body>" in a CSS
    # comment broke the whole style once, and the page went left to right
    body = RTL_STYLE.removeprefix("<style>").removesuffix("</style>")
    assert "<" not in body and ">" not in body.replace("body > div", "")


def test_an_english_title_in_a_hebrew_sentence_is_isolated():
    # without FSI ... PDI the "?" and the quote marks jump to the wrong side
    text = t("picker.saved", "he", title="Dune")
    assert "⁨Dune⁩" in text
    assert t("picker.saved", "en", title="Dune") == "The cover of 'Dune' was updated"
