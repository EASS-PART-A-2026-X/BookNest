"""Add a book: the cover spot on top (add_cover.py), the form; once saved,
the new book's card opens.

(?lang= comes along with st.switch_page by itself: the language button binds it.
The next visit to this page starts with an empty form.)"""

import streamlit as st

import api
from add_cover import add_cover
from analytics import track
from book_form import book_form, show_save_error
from books_data import books_changed, flash, show_flash
from design import eyebrow
from forms import book_payload
from i18n import Lang, t

lang: Lang = st.session_state["lang"]  # set by the language button in streamlit_app.py
show_flash()  # a message left by the last action, e.g. "'Dune' was added"

ROUND = "add_round"  # session_state: a new number gives a new, empty form

st.html(eyebrow(t("add.eyebrow", lang)))
st.title(t("add.title", lang))
round_ = st.session_state.setdefault(ROUND, 0)
add_cover(f"add-{round_}", lang)  # before the form: it may fill the cover link
values = book_form(lang, None, prefix=f"add-{round_}")

if st.button(t("add.save", lang), type="primary", icon=":material/add:"):
    try:
        book = api.create_book(book_payload(values, lang))
    except api.ApiError as exc:
        show_save_error(exc, lang, values)
    else:
        books_changed()
        track("book_added", source="form", status=book.status, lang=lang)
        flash(t("add.done", lang, title=book.title))
        st.session_state[ROUND] = round_ + 1
        st.switch_page("views/book.py", query_params={"id": str(book.id)})

st.page_link(
    "views/library.py", label=t("add.to_library", lang), icon=":material/book_2:"
)
