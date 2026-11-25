"""The numbers on the Statistics and Series pages. No Streamlit, no HTTP."""

from datetime import date

from api import Book, SeriesSummary, Status


def read_this_year(books: list[Book], today: date) -> int:
    """Books finished in this calendar year."""
    return sum(
        1
        for book in books
        if book.status == Status.FINISHED
        and book.finished_at is not None
        and book.finished_at.year == today.year
    )


def reading_now(books: list[Book]) -> int:
    return sum(1 for book in books if book.status == Status.READING)


def average_rating(books: list[Book]) -> float | None:
    """The average of the books that have a rating; None when none has one."""
    ratings = [book.rating for book in books if book.rating is not None]
    if not ratings:
        return None
    return sum(ratings) / len(ratings)


def active_series(series: list[SeriesSummary]) -> int:
    """Series I started (read at least one book) that still have a next book."""
    return sum(1 for s in series if s.read_count > 0 and s.next_to_read is not None)


def series_books(books: list[Book], name: str) -> list[Book]:
    """The books of one series (any letter case), in position order; books
    without a position last, in the order they were added."""
    in_series = [
        book
        for book in books
        if book.series_name is not None and book.series_name.lower() == name.lower()
    ]
    return sorted(
        in_series,
        key=lambda book: (book.series_position is None, book.series_position or 0),
    )
