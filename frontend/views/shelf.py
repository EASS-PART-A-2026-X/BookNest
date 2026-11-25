"""One shelf of the bookcase (?shelf=finished|reading|want): a card per book.

Not in the menu: the gold books on the home page lead here."""

import streamlit as st

from books_data import load_books, load_or_stop, show_flash
from design import book_card
from filters import series_label, stars
from i18n import STATUS_LABELS, Lang, t
from quick import start_new_book
from stats import SHELVES, shelf_books

lang: Lang = st.session_state["lang"]  # set by the language button in streamlit_app.py
show_flash()

shelf = st.query_params.get("shelf", "")
if shelf not in SHELVES:  # an old or mistyped link: back to the bookcase
    st.switch_page("views/home.py", query_params={})

st.page_link(
    "views/home.py",
    label=t("shelf.back", lang),
    icon=":material/arrow_back:",
)
st.title(t(f"gold.{shelf}", lang))
st.caption(t(f"shelf.sub.{shelf}", lang))
if shelf == "reading" and st.button(
    t("quick.start.button", lang), type="primary", icon=":material/add:"
):
    start_new_book(lang)

books = shelf_books(load_or_stop(lang, load_books), shelf)
if not books:
    st.info(
        t("shelf.empty.body", lang),
        title=t("shelf.empty.title", lang),
        icon=":material/menu_book:",
    )
    st.page_link("views/add_book.py", label=t("nav.add", lang), icon=":material/add:")
    st.stop()

labels = STATUS_LABELS[lang]
grid = st.container(horizontal=True, gap="medium")
for book in books:
    with grid.container(key=f"card_{book.id}", width=340):
        st.html(
            book_card(book, labels[book.status], series_label(book), stars(book.rating))
        )
        st.page_link(
            "views/book.py",
            label=t("shelf.open", lang),
            icon=":material/menu_book:",
            query_params={"id": str(book.id)},
        )
