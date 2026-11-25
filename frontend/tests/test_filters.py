# Testing strategy for filters.py.
#   stars:   boundaries 1 and 5 | no rating
#   series:  name and position | name only | no series
#   filter:  no filter keeps all | by status | several statuses | text in title,
#            author or series | any letter case | spaces around the text | no match
#   dates:   Hebrew 17.01.2026 | English 17 Jan 2026 | no date -> —
from datetime import date

import pytest

from api import Book, Status
from filters import filter_books, nice_date, series_label, stars
from tests.conftest import book_json


def book(book_id, title="A book", **fields):
    return Book.model_validate(book_json(book_id, title, **fields))


LIBRARY = [
    book(1, "The Final Empire", series_name="Mistborn", series_position=1),
    book(2, "The Well of Ascension", status="reading", series_name="Mistborn"),
    book(3, "The Name of the Wind", author="Patrick Rothfuss", status="want_to_read"),
]


def ids(books):
    return [b.id for b in books]


@pytest.mark.parametrize(
    ("rating", "expected"), [(1, "★☆☆☆☆"), (5, "★★★★★"), (None, "")]
)
def test_stars(rating, expected):
    assert stars(rating) == expected


def test_series_label():
    assert series_label(LIBRARY[0]) == "Mistborn #1"
    assert series_label(LIBRARY[1]) == "Mistborn"
    assert series_label(LIBRARY[2]) == ""


def test_no_filter_keeps_every_book():
    assert ids(filter_books(LIBRARY, [], "")) == [1, 2, 3]


def test_filter_by_status():
    assert ids(filter_books(LIBRARY, [Status.READING], "")) == [2]


def test_filter_by_several_statuses():
    chosen = [Status.READING, Status.WANT_TO_READ]

    assert ids(filter_books(LIBRARY, chosen, "")) == [2, 3]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("wind", [3]),  # title
        ("rothfuss", [3]),  # author
        ("mistborn", [1, 2]),  # series
        ("SANDERSON", [1, 2]),  # any letter case
        ("  well  ", [2]),  # spaces around are ignored
        ("dune", []),  # nothing matches
    ],
)
def test_filter_by_text(text, expected):
    assert ids(filter_books(LIBRARY, [], text)) == expected


def test_status_and_text_together():
    assert ids(filter_books(LIBRARY, [Status.FINISHED], "mistborn")) == [1]


def test_nice_date_in_each_language():
    day = date(2026, 1, 7)

    assert nice_date(day, "he") == "07.01.2026"
    assert nice_date(day, "en") == "7 Jan 2026"
    assert nice_date(None, "en") == "—"
