"""Small display helpers with no Streamlit and no HTTP, so they are easy to test."""

from collections.abc import Collection
from datetime import date

from api import Book, Status


def stars(rating: int | None) -> str:
    """4 -> '★★★★☆'; no rating -> ''."""
    if rating is None:
        return ""
    return "★" * rating + "☆" * (5 - rating)


def series_label(book: Book) -> str:
    """'Mistborn #2', or just 'Mistborn' without a position."""
    if book.series_name is None:
        return ""
    if book.series_position is None:
        return book.series_name
    return f"{book.series_name} #{book.series_position}"


def filter_books(
    books: list[Book], statuses: Collection[Status], text: str
) -> list[Book]:
    """Keep books with one of the statuses (none chosen = all) whose title, author
    or series contains the text, in any letter case."""
    needle = text.strip().lower()

    def matches(book: Book) -> bool:
        if statuses and book.status not in statuses:
            return False
        haystack = f"{book.title}\n{book.author}\n{book.series_name or ''}"
        return needle in haystack.lower()

    return [book for book in books if matches(book)]


MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")  # fmt: skip


def nice_date(day: date | None, lang: str) -> str:
    """'17.01.2026' in Hebrew, '17 Jan 2026' in English, '—' for no date."""
    if day is None:
        return "—"
    if lang == "he":
        return day.strftime("%d.%m.%Y")
    return f"{day.day} {MONTHS[day.month - 1]} {day.year}"
