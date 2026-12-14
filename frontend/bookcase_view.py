"""The bookcase on the home page: the finished books on wooden shelves, each
author in a corner of their own, each series in order.

Always CASE_SHELVES shelves, filled from the top, each showing SHELF_PLACES
books at once; a longer shelf turns with arrows (its turn is kept in
st.session_state), so a big library does not make a long page. The first empty
shelf invites to add a book. On a phone a shelf also scrolls sideways.

Built from Streamlit containers, not one block of HTML, so every book can carry
a st.page_link to its card: a click opens it without reloading the site. The
look (wood, shelves, plates, bookends, arrows) is CSS in design.py, keyed to the
containers' names: case, case_shelves, case_row_N, case_strip_N, case_author_N_M,
case_series_N_M_K, case_b_ID, case_prev_N, case_next_N and case_invite."""

import streamlit as st

from analytics import track
from api import Book
from design import (
    author_plate,
    series_line,
    shelf_book,
    shelf_gap,
    shelf_invite,
    shelf_turn,
)
from filters import stars
from i18n import Lang, t
from stats import (
    CASE_SHELVES,
    AuthorShelf,
    Gap,
    SeriesRun,
    case_shelves,
    shelf_page,
    shelf_pages,
)


def show_bookcase(case: list[AuthorShelf], lang: Lang) -> None:
    """Draw the bookcase: every shelf, the empty ones too."""
    shelves = case_shelves(case)
    with st.container(key="case", gap=None):
        with st.container(key="case_shelves", gap=None):
            for i in range(CASE_SHELVES):
                if i < len(shelves):
                    _shelf(i, shelves[i], lang)
                else:
                    _empty_shelf(i, invite=i == len(shelves), lang=lang)


def _empty_shelf(i: int, invite: bool, lang: Lang) -> None:
    """A shelf with no books yet; the first one invites to add a book."""
    with st.container(horizontal=True, key=f"case_row_{i}", gap=None):
        with st.container(
            horizontal=True,
            key=f"case_strip_{i}",
            gap=None,
            vertical_alignment="bottom",
        ):
            if invite:
                with st.container(key="case_invite", gap=None, width="content"):
                    st.html(shelf_invite(t("case.invite", lang), t("nav.add", lang)))
                    st.page_link("views/add_book.py", label=t("nav.add", lang))


def _turn(key: str, page: int, direction: str) -> None:
    """An arrow: show another part of the shelf, and count the click."""
    st.session_state[key] = page
    track("shelf_turned", direction=direction)


def _shelf(i: int, shelf: list[AuthorShelf], lang: Lang) -> None:
    """One shelf: the books of its current turn, and arrows when it has more.
    The turn is kept per shelf; if the books changed, it stays in range."""
    pages = shelf_pages(shelf)
    key = f"case_page_{i}"
    page = min(st.session_state.get(key, 0), pages - 1)
    with st.container(horizontal=True, key=f"case_row_{i}", gap=None):
        with st.container(
            horizontal=True,
            key=f"case_strip_{i}",
            gap=None,
            vertical_alignment="bottom",
        ):
            for j, author in enumerate(shelf_page(shelf, page)):
                _author(author, f"{i}_{j}", lang)
        # the arrows point the way the shelf goes on: left in Hebrew
        back, on = ("forward", "back") if lang == "he" else ("back", "forward")
        if page > 0:
            st.button(
                t("case.prev", lang),
                icon=f":material/arrow_{back}:",
                key=f"case_prev_{i}",
                on_click=_turn,
                args=(key, page - 1, "back"),
            )
        if page < pages - 1:
            st.button(
                t("case.next", lang),
                icon=f":material/arrow_{on}:",
                key=f"case_next_{i}",
                on_click=_turn,
                args=(key, page + 1, "next"),
            )
        if pages > 1:
            st.html(shelf_turn(page + 1, pages))


def _author(author: AuthorShelf, key: str, lang: Lang) -> None:
    with st.container(
        horizontal=True,
        key=f"case_author_{key}",
        gap=None,
        width="content",
        vertical_alignment="bottom",
    ):
        for k, run in enumerate(author.series):
            _series(run, f"{key}_{k}", lang)
        for book in author.single:
            _book(book, "", lang)
        st.html(author_plate(author.author))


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
