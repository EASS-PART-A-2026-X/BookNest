"""Editing a book on its own card: the whole form (title, author, cover and
everything else), saving only what changed, and deleting after a "Yes".

The card (views/book.py) switches between showing the book and this form;
there is no separate edit page. Streamlit only; the HTTP calls stay in api.py.
"""

from typing import Any

import streamlit as st

import api
from analytics import track
from api import Book, Status
from book_form import book_form, edit_prefix, refill_edit_form, show_save_error
from books_data import books_changed, flash
from cover_picker import close_picker, open_picker
from design import cover
from forms import changed_fields
from i18n import Lang, t

EDITING = "editing"  # session_state: the id of the book whose card is a form
CONFIRM = "confirm_delete"  # session_state: the id of the book waiting for "Yes"


def start_editing(book: Book) -> None:
    st.session_state[EDITING] = book.id


def is_editing(book: Book) -> bool:
    return st.session_state.get(EDITING) == book.id


def stop_editing(book: Book) -> None:
    """Back to the card; the next edit starts from what the server holds."""
    st.session_state.pop(EDITING, None)
    st.session_state.pop(CONFIRM, None)
    close_picker()
    refill_edit_form(book.id)


def book_editor(book: Book, lang: Lang) -> None:
    """The cover with "Edit cover" beside it, the form, and Save / Discard /
    Delete under it."""
    with st.container(
        horizontal=True, vertical_alignment="center", key="edit_cover", gap="medium"
    ):
        st.html(cover(book, "cover"), width="content")
        if st.button(
            t("edit.cover", lang), icon=":material/image_search:", key="find_cover"
        ):
            open_picker(book)
    values = book_form(lang, book, prefix=edit_prefix(book.id))
    with st.container(horizontal=True, key="editor_buttons"):
        save = st.button(
            t("edit.save", lang), type="primary", icon=":material/save:", key="save"
        )
        cancel = st.button(t("edit.cancel", lang), key="edit_cancel")
        delete = st.button(
            t("delete.button", lang), icon=":material/delete:", key="delete"
        )

    if cancel:
        stop_editing(book)
        st.rerun()
    if delete:
        st.session_state[CONFIRM] = book.id
    if save:
        _save(book, values, lang)
    if st.session_state.get(CONFIRM) == book.id:
        _confirm_delete(book, values, lang)


def _save(book: Book, values: dict[str, Any], lang: Lang) -> None:
    changes = changed_fields(book, values)
    if not changes:
        st.info(t("edit.nothing", lang), icon=":material/info:")
        return
    try:
        saved = api.update_book(book.id, changes)
    except api.ApiError as exc:
        show_save_error(exc, lang, values)
        return
    books_changed()
    track("book_updated", fields=sorted(changes), lang=lang)
    finished_now = saved.status == Status.FINISHED != book.status
    key = "edit.finished" if finished_now else "edit.done"
    flash(t(key, lang, title=saved.title), celebrate=finished_now)
    stop_editing(book)
    st.rerun()


def _confirm_delete(book: Book, values: dict[str, Any], lang: Lang) -> None:
    """Deleting takes two clicks: the first only asks."""
    with st.container(border=True):
        st.warning(
            t("delete.confirm", lang, title=book.title), icon=":material/warning:"
        )
        yes, no = st.columns(2)
        if yes.button(t("delete.yes", lang), type="primary", key="delete-yes"):
            try:
                api.delete_book(book.id)
            except api.NotFound:
                pass  # already gone, which is what was asked for
            except api.ApiError as exc:
                show_save_error(exc, lang, values)
                return
            stop_editing(book)
            books_changed()
            track("book_deleted", lang=lang)
            flash(t("delete.done", lang, title=book.title))
            # the card has nothing left to show; {}: keep ?lang= (clearing fails)
            st.switch_page("views/home.py", query_params={})
        if no.button(t("delete.cancel", lang), key="delete-no"):
            del st.session_state[CONFIRM]
            st.rerun()
