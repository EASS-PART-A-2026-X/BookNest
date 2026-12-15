"""The book card (?id=): one book as a page of a reading journal.

"Edit book" turns the card into the whole form (book_editor.py): title,
author, cover and the rest, and deleting. "Change cover" opens the cover
search right here.

In Hebrew the first column stands on the right, so the details are on the
right and the rating and review on the left, as in the mockup. Not in the menu: a
cover on the home page leads here."""

from datetime import date

import streamlit as st

import api
from analytics import track
from api import Status
from book_editor import book_editor, is_editing, start_editing
from book_form import show_save_error
from books_data import books_changed, flash, load_books, load_or_stop, show_flash
from cover_picker import cover_picker, open_picker
from cover_picker import is_open as picker_is_open
from design import (
    big_cover,
    chip,
    day_note,
    day_sum,
    journal_fields,
    journal_heading,
    rating_stars,
    review_paper,
)
from filters import nice_date, series_label
from forms import start_changes
from genres import genre_label
from i18n import STATUS_LABELS, Lang, t
from quick import finish_book
from stats import reading_time

lang: Lang = st.session_state["lang"]  # set by the language button in streamlit_app.py
show_flash()

books = {book.id: book for book in load_or_stop(lang, load_books)}
wanted = st.query_params.get("id", "")
book = books.get(int(wanted)) if wanted.isdigit() else None
if book is None:  # deleted or mistyped
    st.info(
        t("book.missing.body", lang),
        title=t("book.missing.title", lang),
        icon=":material/search_off:",
    )
    st.page_link("views/home.py", label=t("shelf.back", lang), icon=":material/home:")
    st.stop()

# Back to the shelf on one side; on the other, the whole book in a form
links = st.container(
    horizontal=True,
    horizontal_alignment="distribute",
    key="card_links",  # not book_…: that is a cover overlay (design.py)
)
links.page_link(
    "views/home.py",
    label=t("book.back", lang),
    icon=":material/arrow_back:",
)
editing = is_editing(book)
if not editing and links.button(
    t("book.edit_all", lang), icon=":material/edit:", key="edit_all"
):
    start_editing(book)
    st.rerun()

# An old link (?cover=1, from before the edit page left): the cover search, once
if st.query_params.get("cover") == "1":
    del st.query_params["cover"]
    open_picker(book)

if editing:
    st.html(journal_heading(t("edit.title.book", lang, title=book.title)))
    book_editor(book, lang)
    if picker_is_open(book):
        cover_picker(book, lang)
    st.stop()

# From "Back to my book" on the home page: open the review window once.
# The flag leaves the address at once, so a reload does not open it again
if st.query_params.get("write") == "1":
    del st.query_params["write"]
    if book.status in (Status.READING, Status.FINISHED):
        finish_book(book, lang)

today = date.today()
with st.container(key="journal"):
    st.caption(t("book.kicker", lang))
    st.title(book.title)
    st.markdown(book.author)

    about, review = st.columns(2, gap="large")
    with about:
        st.html(big_cover(book))
        # a cover found by itself may be wrong: choose another, or add one
        if st.button(
            t("book.cover.change" if book.cover_url else "book.cover.add", lang),
            icon=":material/image_search:",
            key="change_cover",
            type="tertiary",
        ):
            open_picker(book)
        status_label = t("field.status", lang)
        st.html(
            journal_heading(t("book.about", lang))
            + journal_fields(
                [
                    (t("field.title", lang), book.title),
                    (t("field.author", lang), book.author),
                    (t("field.genre", lang), genre_label(book.genre, lang) or "—"),
                    (t("field.series_name", lang), series_label(book) or "—"),
                    (status_label, chip(STATUS_LABELS[lang][book.status], book.status)),
                    (t("field.started_at", lang), nice_date(book.started_at, lang)),
                    (t("field.finished_at", lang), nice_date(book.finished_at, lang)),
                ],
                raw=(status_label,),
            )
        )
        spent = reading_time(book, today)
        if spent.kind in ("done", "so_far") and spent.days is not None:
            note = (
                t("book.weeks", lang, weeks=f"{spent.days / 7:.1f}")
                if spent.kind == "done"
                else t("book.so_far", lang)
            )
            box = day_sum(
                nice_date(spent.end, lang),
                nice_date(spent.start, lang),
                spent.days,
                t("book.days", lang),
                note,
            )
        else:
            box = day_note(t(f"book.{spent.kind}", lang))
        st.html(journal_heading(t("book.time", lang)) + box)

    with review:
        rated = (
            t("book.rated", lang, n=book.rating)
            if book.rating
            else t("book.no_rating", lang)
        )
        st.html(
            journal_heading(t("field.rating", lang))
            + rating_stars(book.rating, rated)
            + journal_heading(t("field.review", lang))
            + review_paper(book.review, t("book.no_review", lang))
        )
        if book.status == Status.READING:
            if st.button(t("book.finish", lang), type="primary", key="book_finish"):
                finish_book(book, lang)
        elif book.status == Status.FINISHED:
            if st.button(t("book.edit", lang), key="book_edit"):
                finish_book(book, lang)
        elif book.status == Status.WANT_TO_READ:
            if st.button(t("book.start", lang), key="book_start"):
                try:
                    started = api.update_book(book.id, start_changes(today))
                except api.ApiError as exc:
                    show_save_error(exc, lang, {})
                else:
                    books_changed()
                    track("book_started", lang=lang)
                    flash(t("quick.started", lang, title=started.title))
                    st.rerun()

# "Change cover": the search under the card, the whole width
if picker_is_open(book):
    cover_picker(book, lang)
