# Testing strategy for design.py (plain HTML and CSS strings, no Streamlit).
#   bookcase: the same every time | 4 shelves with the 5 gold books, each once
#             | no script anywhere
#   cards:    user text is escaped | light covers get dark text | unreleased
#             is dashed
#   bars:     the largest count is the full bar | empty -> the "none" text
#             | labels escaped
#   journal:  stars: the first N gold | review escaped, a hint when none
#             | field values escaped, except HTML this module made
import re

from api import Book, Status
from design import (
    NAV_BOOKS,
    NavSlot,
    bars,
    book_card,
    bookcase,
    chip,
    journal_fields,
    rating_stars,
    review_paper,
    sparkles,
)
from tests.conftest import book_json


def book(book_id, **fields):
    return Book.model_validate(book_json(book_id, **fields))


def test_bookcase_is_the_same_on_every_visit():
    assert bookcase() == bookcase()
    assert sparkles() == sparkles()


def test_bookcase_has_four_shelves_and_each_gold_book_once():
    shelves = bookcase()

    slots = [
        part.target for shelf in shelves for part in shelf if isinstance(part, NavSlot)
    ]
    assert len(shelves) == 4
    assert sorted(slots) == sorted(NAV_BOOKS)


def test_no_script_in_any_html():
    html = "".join(p for shelf in bookcase() for p in shelf if isinstance(p, str))
    html += sparkles() + book_card(book(1), "Finished", "", "")

    assert "<script" not in html.lower()


def test_book_card_escapes_what_the_user_typed():
    card = book_card(
        book(1, title="<b>Dune</b>", author="A & B"), "Finished", "S <1>", "★"
    )

    assert "<b>Dune</b>" not in card
    assert "&lt;b&gt;Dune&lt;/b&gt;" in card
    assert "A &amp; B" in card and "S &lt;1&gt;" in card


def test_unreleased_chip_is_dashed():
    assert "chip dashed" in book_card(book(1, status="unreleased"), "x", "", "")
    assert "chip dashed" not in book_card(book(1), "x", "", "")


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
