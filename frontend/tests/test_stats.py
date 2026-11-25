# Testing strategy for stats.py (pure functions, no Streamlit).
#   this year: finished this year counts | last year, or no finish date, does not
#   average:   only rated books | None when nothing is rated
#   active:    started with a next book counts | finished series, not started, no
#   series:    any letter case | position order, no position last
from datetime import date

from api import Book, SeriesSummary
from stats import (
    active_series,
    average_rating,
    read_this_year,
    reading_now,
    series_books,
)
from tests.conftest import book_json, series_json

TODAY = date(2026, 11, 25)


def book(book_id, **fields):
    return Book.model_validate(book_json(book_id, **fields))


def series(name, read, known, **fields):
    return SeriesSummary.model_validate(series_json(name, read, known, **fields))


def test_read_this_year_counts_only_this_year():
    books = [
        book(1, finished_at="2026-01-17"),
        book(2, finished_at="2026-11-20"),
        book(3, finished_at="2025-12-31"),  # last year
        book(4, finished_at=None),  # finished, date unknown
        book(5, status="reading", started_at="2026-11-01"),
    ]

    assert read_this_year(books, TODAY) == 2


def test_reading_now():
    books = [book(1, status="reading"), book(2), book(3, status="want_to_read")]

    assert reading_now(books) == 1


def test_average_counts_only_rated_books():
    books = [book(1, rating=5), book(2, rating=3), book(3, rating=None)]

    assert average_rating(books) == 4.0


def test_average_is_none_when_nothing_is_rated():
    assert average_rating([book(1), book(2, status="reading")]) is None
    assert average_rating([]) is None


def test_active_series_are_started_and_have_a_next_book():
    next_book = book_json(9, status="want_to_read")
    all_series = [
        series("Started", 1, 3, next_to_read=next_book),  # counts
        series("Done", 2, 2),  # nothing next
        series("Not started", 0, 2, next_to_read=next_book),  # nothing read yet
    ]

    assert active_series(all_series) == 1


def test_series_books_any_letter_case_in_position_order():
    books = [
        book(1, title="Three", series_name="Mistborn", series_position=3),
        book(2, title="No number", series_name="MISTBORN"),
        book(3, title="One", series_name="mistborn", series_position=1),
        book(4, title="Other", series_name="Kingkiller", series_position=1),
    ]

    titles = [b.title for b in series_books(books, "Mistborn")]

    assert titles == ["One", "Three", "No number"]
