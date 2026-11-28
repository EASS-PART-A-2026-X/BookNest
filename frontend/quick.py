"""The quick windows: "I started a new book" and "I finished it" (st.dialog).

What they send is built in forms.py and sent by api.py; a failed save shows the
same messages as the book form (show_save_error)."""

from datetime import date
from typing import Any

import streamlit as st

import api
from analytics import track
from api import Book, Status
from book_form import genre_select, show_save_error
from books_data import books_changed, flash
from forms import finish_changes, start_payload
from i18n import Lang, t


def start_new_book(lang: Lang) -> None:
    """Open the "I started a new book" window."""

    @st.dialog(t("quick.start.title", lang))
    def window() -> None:
        st.caption(t("quick.start.sub", lang))
        with st.form("quick_start", border=False):
            values: dict[str, Any] = {
                "title": st.text_input(t("field.title", lang)),
                "author": st.text_input(t("field.author", lang)),
                "genre": genre_select(
                    st, t("field.genre", lang), None, lang, "qs_genre"
                ),
            }
            series, position = st.columns([3, 1])
            values["series_name"] = series.text_input(t("field.series_name", lang))
            values["series_position"] = position.number_input(
                t("field.series_position", lang), min_value=1, step=1, value=None
            )
            saved = st.form_submit_button(t("quick.save", lang), type="primary")
        if not saved:
            return
        if not values["title"].strip() or not values["author"].strip():
            st.error(t("quick.need", lang), icon=":material/edit_note:")
            return
        try:
            book = api.create_book(start_payload(values, lang, date.today()))
        except api.ApiError as exc:
            show_save_error(exc, lang, values)
            return
        books_changed()
        track("book_added", source="quick", status=book.status, lang=lang)
        flash(t("quick.started", lang, title=book.title))
        st.rerun()

    window()


def finish_book(book: Book, lang: Lang) -> None:
    """Open the "I finished it" window: stars and a review. For a book that is
    already finished it edits the rating and review, with no celebration."""
    first_time = book.status != Status.FINISHED

    @st.dialog(t("quick.finish.title", lang, title=book.title))
    def window() -> None:
        st.caption(t("quick.finish.sub", lang))
        st.markdown(f"**{t('field.rating', lang)}**")
        picked = st.feedback(
            "stars",
            key=f"quick_stars_{book.id}",
            default=None if book.rating is None else book.rating - 1,
        )
        review = st.text_area(
            t("field.review", lang),
            value=book.review or "",
            placeholder=t("quick.review.placeholder", lang),
            key=f"quick_review_{book.id}",
        )
        label = "quick.save_finish" if first_time else "quick.save"
        if not st.button(t(label, lang), type="primary", key="quick_finish_save"):
            return
        if picked is None:
            st.error(t("quick.need_stars", lang), icon=":material/star:")
            return
        changes = finish_changes(book, picked + 1, review, date.today())
        try:
            saved = api.update_book(book.id, changes)
        except api.ApiError as exc:
            show_save_error(exc, lang, {})
            return
        books_changed()
        track("book_finished", rating=picked + 1, first_time=first_time, lang=lang)
        if first_time:
            flash(t("quick.finished", lang, title=saved.title), celebrate=True)
        else:
            flash(t("edit.done", lang, title=saved.title))
        st.rerun()

    window()
