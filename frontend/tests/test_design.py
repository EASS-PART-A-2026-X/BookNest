# Testing strategy for design.py (plain HTML and CSS strings, no Streamlit).
#   tiles:    user text is escaped | unreleased is dashed | no script anywhere
#   hero:     words escaped, headline split at "\\n" | mirrored only in English
#   sidebar:  brand and quote escaped
#   bars:     the largest count is the full bar | empty -> the "none" text
#             | labels escaped
#   journal:  stars: the first N gold | review escaped, a hint when none
#             | field values escaped, except HTML this module made
import re

from api import Book, Status
from design import (
    bars,
    book_tile,
    chip,
    eyebrow,
    hero,
    journal_fields,
    rating_stars,
    review_paper,
    sidebar_brand,
    sidebar_quote,
)
from tests.conftest import book_json


def book(book_id, **fields):
    return Book.model_validate(book_json(book_id, **fields))


def test_no_script_in_any_html():
    html = book_tile(book(1), "Finished", "★") + hero("k", "a\nb", "c", flip=False)
    html += sidebar_brand("t") + sidebar_quote("q", "s") + eyebrow("e")

    assert "<script" not in html.lower()


def test_book_tile_escapes_what_the_user_typed():
    tile = book_tile(book(1, title="<b>Dune</b>", author="A & B"), "S <1>", "★")

    assert "<b>Dune</b>" not in tile
    assert "&lt;b&gt;Dune&lt;/b&gt;" in tile
    assert "A &amp; B" in tile and "S &lt;1&gt;" in tile


def test_unreleased_tag_is_dashed():
    assert "tag dashed" in book_tile(book(1, status="unreleased"), "x", "")
    assert "tag dashed" not in book_tile(book(1), "x", "")


def test_unrated_tile_has_no_stars():
    assert 'class="stars"' not in book_tile(book(1), "x", "")
    assert 'class="stars"' in book_tile(book(1), "x", "★★★")


def test_hero_splits_the_headline_and_escapes_the_words():
    html = hero("<k>", "One more page.\nOne <more> world.", "b & c", flip=False)

    assert "One more page.<br>One &lt;more&gt; world." in html
    assert "&lt;k&gt;" in html and "b &amp; c" in html


def test_hero_is_mirrored_only_in_english():
    assert 'class="hero flip"' in hero("k", "h", "b", flip=True)
    assert 'class="hero"' in hero("k", "h", "b", flip=False)


def test_sidebar_texts_are_escaped():
    assert "&lt;x&gt;" in sidebar_brand("<x>")
    quote = sidebar_quote("a < b", "c & d")
    assert "a &lt; b" in quote and "c &amp; d" in quote


def test_bars_scale_to_the_largest_count():
    chart = bars([("Fantasy", 4), ("Thriller", 1)], "None yet")

    assert re.findall(r"--p:(\d+)%", chart) == ["100", "25"]
    assert "<b>4</b>" in chart and "<b>1</b>" in chart


def test_bars_with_nothing_say_so():
    assert "None yet" in bars([], "None yet")
    assert "hrow" not in bars([], "None yet")


def test_bars_escape_labels_and_survive_all_zeros():
    chart = bars([("<i>x</i>", 0)], "none")

    assert "&lt;i&gt;x&lt;/i&gt;" in chart
    assert "--p:0%" in chart


def test_rating_stars_lights_the_first_ones():
    assert rating_stars(3, "3 of 5").count('class="on"') == 3
    assert rating_stars(None, "Not rated").count('class="on"') == 0


def test_review_is_escaped_or_a_hint():
    assert "&lt;script&gt;" in review_paper("<script>", "hint")
    assert 'class="hint">No review' in review_paper(None, "No review")


def test_journal_fields_escape_values_but_keep_chips():
    html = journal_fields(
        [("Title", "<b>Dune</b>"), ("Status", chip("Reading", Status.READING))],
        raw=("Status",),
    )

    assert "&lt;b&gt;Dune" in html
    assert '<span class="chip"' in html
