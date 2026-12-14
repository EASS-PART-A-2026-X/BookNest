"""The bookcase on the home page: the finished books on wooden shelves, each
author in a corner of their own, each series in order.

Built from Streamlit containers, not one block of HTML, so every book can carry
a st.page_link to its card: a click opens it without reloading the site. The
look (wood, shelves, plates, bookends) is CSS in design.py, keyed to the
containers' names: case, case_shelves, case_author_N, case_series_N_M, case_b_ID.
The shelves repeat every row in CSS, so any number of books wraps onto new
shelves."""

import streamlit as st

from api import Book
from design import author_plate, series_line, shelf_book, shelf_gap
from filters import stars
from i18n import Lang, t
from stats import AuthorShelf, Gap, SeriesRun


def show_bookcase(shelves: list[AuthorShelf], lang: Lang) -> None:
    """Draw the bookcase. An empty list draws an empty case."""
    with st.container(key="case", gap=None):
        row = st.container(horizontal=True, key="case_shelves", gap=None)
        for i, shelf in enumerate(shelves):
            with row.container(
                horizontal=True,
                key=f"case_author_{i}",
                gap=None,
                width="content",
                vertical_alignment="bottom",
            ):
                for j, run in enumerate(shelf.series):
                    _series(run, f"{i}_{j}", lang)
                for book in shelf.single:
                    _book(book, "", lang)
                st.html(author_plate(shelf.author))


def _series(run: SeriesRun, key: str, lang: Lang) -> None:
    with st.container(
        horizontal=True,
        key=f"case_series_{key}",
        gap=None,
        width="content",
        vertical_alignment="bottom",
    ):
        st.html(series_line(run.name))
        for slot in run.slots:
            if isinstance(slot, Gap):
                numbers = (
                    str(slot.first)
                    if slot.first == slot.last
                    else f"{slot.first}–{slot.last}"
                )
                st.html(shelf_gap(numbers, t("case.gap", lang)))
            else:
                number = (
                    "" if slot.series_position is None else str(slot.series_position)
                )
                _book(slot, number, lang)


def _book(book: Book, number: str, lang: Lang) -> None:
    """One book: its cover, and over it a link to its card."""
    with st.container(key=f"case_b_{book.id}", gap=None, width="content"):
        st.html(shelf_book(book, number, stars(book.rating)))
        st.page_link(
            "views/book.py",
            label=t("shelf.open", lang),
            query_params={"id": str(book.id)},
        )
