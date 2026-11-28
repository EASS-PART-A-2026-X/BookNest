"""Edit a book: choose it, change it (only the changes are sent), or delete it
after a confirmation."""

import streamlit as st

import api
from analytics import track
from api import Status
from book_form import book_form, show_save_error
from books_data import books_changed, flash, load_books, load_or_stop, show_flash
from design import eyebrow
from forms import changed_fields
from i18n import Lang, t

lang: Lang = st.session_state["lang"]  # set by the language button in streamlit_app.py
CONFIRM = "confirm_delete"  # session_state: the id of the book waiting for "Yes"
show_flash()  # a message left by the last action, e.g. "'Dune' was added"

st.html(eyebrow(t("edit.eyebrow", lang)))
st.title(t("edit.title", lang))
books = {book.id: book for book in load_or_stop(lang, load_books)}

if not books:
    st.info(
        t("empty.body", lang), title=t("empty.title", lang), icon=":material/menu_book:"
    )
    st.page_link("views/add_book.py", label=t("empty.add", lang), icon=":material/add:")
    st.stop()

# From a book card ("Edit the book", ?id=): choose that book once, then drop
# the id from the address so choosing another book is not undone on a rerun
wanted = st.query_params.get("id", "")
if wanted.isdigit():
    del st.query_params["id"]
    if int(wanted) in books:
        st.session_state["edit_book"] = int(wanted)
if st.session_state.get("edit_book") not in books:  # deleted, or other language
    st.session_state["edit_book"] = None  # also clears the name shown in the box
book_id = st.selectbox(
    t("edit.choose", lang),
    options=list(books),
    format_func=lambda i: f"{books[i].title} · {books[i].author}",
    index=None,
    placeholder=t("edit.choose.placeholder", lang),
    key="edit_book",
)
if book_id is None:
    st.stop()
book = books[book_id]

values = book_form(lang, book, prefix=f"edit-{book.id}")
save, find, delete = st.columns([2, 2, 1])

if save.button(t("edit.save", lang), type="primary", icon=":material/save:"):
    changes = changed_fields(book, values)
    if not changes:
        st.info(t("edit.nothing", lang), icon=":material/info:")
    else:
        try:
            saved = api.update_book(book.id, changes)
        except api.ApiError as exc:
            show_save_error(exc, lang, values)
        else:
            books_changed()
            track("book_updated", fields=sorted(changes), lang=lang)
            finished_now = saved.status == Status.FINISHED != book.status
            key = "edit.finished" if finished_now else "edit.done"
            flash(t(key, lang, title=saved.title), celebrate=finished_now)
            st.rerun()

# Look for the cover in Open Library again (the backend searches; nothing is
# typed into the form). The form's cover box is reset, so a later Save does
# not send the old (empty) link back
if find.button(t("cover.find", lang), icon=":material/image_search:", key="find_cover"):
    try:
        found = api.find_cover(book.id)
    except api.ApiError as exc:
        show_save_error(exc, lang, values)
    else:
        if found.cover_url and found.cover_url != book.cover_url:
            books_changed()
            st.session_state.pop(f"edit-{book.id}-cover_url", None)
            flash(t("cover.found", lang, title=found.title))
            st.rerun()
        st.info(t("cover.none", lang), icon=":material/image_not_supported:")

if delete.button(t("delete.button", lang), icon=":material/delete:", width="stretch"):
    st.session_state[CONFIRM] = book.id

# Deleting takes two clicks: the first only asks
if st.session_state.get(CONFIRM) == book.id:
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
                st.stop()
            del st.session_state[CONFIRM]
            books_changed()
            track("book_deleted", lang=lang)
            flash(t("delete.done", lang, title=book.title))
            st.rerun()  # the book is no longer in the list: "Choose a book" again
        if no.button(t("delete.cancel", lang), key="delete-no"):
            del st.session_state[CONFIRM]
            st.rerun()
