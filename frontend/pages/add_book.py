"""Add a book: the form, then back to the library with a short message."""

import streamlit as st

import api
from book_form import book_form, show_save_error
from books_data import books_changed, flash, show_flash
from forms import book_payload
from i18n import Lang, t

lang: Lang = st.session_state["lang"]  # set by the language button in streamlit_app.py
show_flash()  # a message left by the last action, e.g. "'Dune' was added"

st.title(t("add.title", lang))
st.caption(t("add.language", lang))
values = book_form(lang, None, prefix="add")

if st.button(t("add.save", lang), type="primary", icon=":material/add:"):
    try:
        book = api.create_book(book_payload(values, lang))
    except api.ApiError as exc:
        show_save_error(exc, lang, values)
    else:
        books_changed()
        flash(t("add.done", lang, title=book.title))
        st.switch_page("pages/library.py")
