"""Home: the library illustration, four summary cards, and the shelf: status
tabs over a grid of covers. Each cover leads to its book card.

The tab lives in the URL (?shelf=reading), so a reload and the book card's
"Back to the shelf" link return to the same tab."""

from datetime import date

import streamlit as st

from analytics import track
from books_data import load_books, load_or_stop, load_series, show_flash
from design import book_tile, eyebrow, hero, quote_line
from filters import stars
from i18n import STATUS_LABELS, Lang, t
from quick import start_new_book
from quotes import HOME_QUOTE
from stats import (
    ORDERS,
    SHELVES,
    average_rating,
    current_book,
    current_series,
    finished_total,
    read_this_year,
    reading_now,
    shelf_books,
    sort_books,
)

lang: Lang = st.session_state["lang"]  # set by the language button in streamlit_app.py
show_flash()

st.html(quote_line(*HOME_QUOTE[lang]))
st.title(t("home.title", lang))

books = load_or_stop(lang, load_books)
series = load_or_stop(lang, load_series)


def show_shelf(shelf: str) -> None:
    """Open a status tab: in the widget, in the URL, and in analytics."""
    st.session_state["shelf_tab"] = shelf
    st.query_params["shelf"] = shelf
    track("shelf_filtered", shelf=shelf)


with st.container(key="hero"):
    st.html(
        hero(
            t("hero.kicker", lang),
            t("hero.headline", lang),
            t("hero.body", lang),
            flip=lang == "en",
        )
    )
    # "Back to my story": the book I'm reading now, with its review window
    # open (?write=1). Reading nothing: start a new book instead
    reading = current_book(books)
    with st.container(key="hero_button"):
        if reading is not None:
            st.page_link(
                "views/book.py",
                label=t("hero.button", lang),
                icon=":material/auto_stories:",
                query_params={"id": str(reading.id), "write": "1"},
            )
        elif st.button(t("quick.start.button", lang), icon=":material/add:"):
            start_new_book(lang)

with st.container(horizontal=True, key="summary"):
    st.metric(
        t("stats.this_year", lang),
        read_this_year(books, date.today()),
        delta=t("home.read_total", lang, n=finished_total(books)),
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

if not books:
    st.info(t("home.empty", lang), icon=":material/menu_book:")
    st.page_link("views/add_book.py", label=t("empty.add", lang), icon=":material/add:")
    st.stop()

# --- the shelf ---
st.html(eyebrow(t("shelf.eyebrow", lang)))
st.subheader(t("shelf.title", lang))
counts = {shelf: len(shelf_books(books, shelf)) for shelf in SHELVES}


def tab_name(shelf: str) -> str:
    return t("shelf.tab", lang, name=t(f"shelf.{shelf}", lang), count=counts[shelf])


row = st.container(
    horizontal=True, vertical_alignment="center", key="shelf_row", gap="medium"
)
# Not bound to the URL by Streamlit: that would put the label with its count in
# it (?shelf=Read+2). The URL holds the tab's own name, ?shelf=finished
wanted = st.query_params.get("shelf", "all")
shelf = row.segmented_control(
    t("shelf.label", lang),
    options=list(SHELVES),
    format_func=tab_name,
    default=wanted if wanted in SHELVES else "all",
    required=True,
    key="shelf_tab",
    label_visibility="collapsed",
    on_change=lambda: show_shelf(st.session_state["shelf_tab"]),
)
order = row.selectbox(
    t("sort.label", lang),
    ORDERS,
    format_func=lambda order: t(f"sort.{order}", lang),
    key="order",
    label_visibility="collapsed",
    width=190,
)
if shelf == "reading" and row.button(
    t("quick.start.button", lang),
    type="primary",
    icon=":material/add:",
    key="quick_start",
):
    start_new_book(lang)

shown = sort_books(shelf_books(books, shelf), order)
if not shown:
    st.info(
        t("shelf.empty.body", lang),
        title=t("shelf.empty.title", lang),
        icon=":material/menu_book:",
    )
    st.page_link("views/add_book.py", label=t("nav.add", lang), icon=":material/add:")
    st.stop()

labels = STATUS_LABELS[lang]
grid = st.container(horizontal=True, key="grid")
for book in shown:
    with grid.container(key=f"book_{book.id}", width=220):
        st.html(book_tile(book, labels[book.status], stars(book.rating)))
        st.page_link(
            "views/book.py",
            label=t("shelf.open", lang),
            query_params={"id": str(book.id)},
        )
