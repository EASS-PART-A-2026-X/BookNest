"""Home: the library illustration, the bookcase with every book I finished
(each author in a corner of their own, each series in order), the four summary
cards, and two small cards: the books I'm reading now and the ones I want to
read. Each cover leads to its book card."""

from datetime import date

import streamlit as st

from api import Book
from bookcase_view import show_bookcase
from books_data import load_books, load_or_stop, load_series, show_flash
from design import cover, eyebrow, hero, quote_line
from filters import stars
from i18n import Lang, t
from quick import start_new_book
from quotes import HOME_QUOTE
from stats import (
    average_rating,
    bookcase,
    current_book,
    current_series,
    finished_total,
    read_this_year,
    reading_books,
    reading_now,
    want_books,
)

WANT_SHOWN = 6  # covers on the "Want to read" card; the rest are on All books

lang: Lang = st.session_state["lang"]  # set by the language button in streamlit_app.py
show_flash()

st.html(quote_line(*HOME_QUOTE[lang]))
st.title(t("home.title", lang))

books = load_or_stop(lang, load_books)
series = load_or_stop(lang, load_series)

with st.container(key="hero"):
    st.html(
        hero(
            t("hero.kicker", lang),
            t("hero.headline", lang),
            t("hero.body", lang),
            flip=lang == "en",
        )
    )
    # "Back to my book": the book I'm reading now, with its review window
    # open (?write=1). Reading nothing: start a new book instead. Beside it,
    # "Add a book" (on the other pages it is in the top row)
    reading = current_book(books)
    with st.container(key="hero_button", horizontal=True):
        if reading is not None:
            st.page_link(
                "views/book.py",
                label=t("hero.button", lang),
                icon=":material/auto_stories:",
                query_params={"id": str(reading.id), "write": "1"},
            )
        elif st.button(t("quick.start.button", lang), icon=":material/add:"):
            start_new_book(lang)
        with st.container(key="hero_add", width="content"):
            st.page_link(
                "views/add_book.py",
                label=t("nav.add", lang),
                icon=":material/add_circle:",
            )

if not books:
    st.info(t("home.empty", lang), icon=":material/menu_book:")
    st.page_link("views/add_book.py", label=t("empty.add", lang), icon=":material/add:")
    st.stop()

# --- the bookcase ---
finished = finished_total(books)
with st.container(
    horizontal=True, vertical_alignment="bottom", key="case_head", gap="medium"
):
    with st.container(gap=None):
        st.html(eyebrow(t("case.eyebrow", lang)))
        st.subheader(t("case.title", lang))
        st.caption(
            t("case.count", lang, count=finished) if finished else t("case.empty", lang)
        )
    st.page_link(
        "views/library.py", label=t("case.all", lang), icon=":material/book_2:"
    )
show_bookcase(bookcase(books), lang)

# --- the numbers ---
with st.container(horizontal=True, key="summary"):
    st.metric(
        t("stats.this_year", lang),
        read_this_year(books, date.today()),
        delta=t("home.read_total", lang, n=finished),
        delta_color="off",
        delta_arrow="off",
        border=True,
    )
    st.metric(t("stats.reading", lang), reading_now(books), border=True)
    average = average_rating(books)
    st.metric(
        t("stats.average", lang),
        "—" if average is None else f"{average:.1f}",
        delta=None if average is None else stars(round(average)),
        delta_color="off",
        delta_arrow="off",
        border=True,
    )
    with st.container(border=True, key="tile_series"):
        active = current_series(series)
        if active is None:
            st.caption(t("home.series", lang))
            st.markdown(t("home.series.none", lang))
        else:
            st.caption(f"{t('home.series', lang)}: **{active.name}**")
            st.progress(
                active.read_count / active.known_count,
                text=t(
                    "series.progress",
                    lang,
                    read=active.read_count,
                    known=active.known_count,
                ),
            )


# --- not on the shelves yet: reading now, and want to read ---
def mini_covers(shown: list[Book]) -> None:
    """Small covers in a row, each a link to its book card."""
    with st.container(horizontal=True, gap="small"):
        for book in shown:
            with st.container(key=f"mini_{book.id}", width="content"):
                st.html(cover(book, "cover mini"))
                st.page_link(
                    "views/book.py", label=book.title, query_params={"id": str(book.id)}
                )


ahead = want_books(books)
now = reading_books(books)
with st.container(horizontal=True, key="side", gap="medium"):
    with st.container(key="card_reading"):
        st.markdown(f"**{t('side.reading', lang)}**")
        if now:
            mini_covers(now)
        else:
            st.caption(t("side.reading.none", lang))
        # the hero offers this only when nothing is being read; here it always is
        if st.button(
            t("quick.start.button", lang), icon=":material/add:", key="quick_start"
        ):
            start_new_book(lang)
    with st.container(key="card_want"):
        st.markdown(f"**{t('side.want', lang, count=len(ahead))}**")
        if ahead:
            mini_covers(ahead[:WANT_SHOWN])
        else:
            st.caption(t("side.want.none", lang))
