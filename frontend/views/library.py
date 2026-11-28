"""All books: every book, in both languages, as a list, Codex's list view,
with a search box and a status filter. Each row opens its book card."""

import streamlit as st

import api
from books_data import (
    books_changed,
    flash,
    load_books,
    load_or_stop,
    show_flash,
    show_load_error,
)
from design import book_row, eyebrow
from filters import filter_books, nice_date, series_label, stars
from i18n import STATUS_LABELS, Lang, t

lang: Lang = st.session_state["lang"]  # set by the language button in streamlit_app.py
show_flash()  # a message left by the last action, e.g. "'Dune' was added"


st.html(eyebrow(t("shelf.eyebrow", lang)))
title, find, refresh = st.columns([4, 2, 1], vertical_alignment="bottom")
title.title(t("library.title", lang))
if refresh.button(
    t("library.refresh", lang),
    icon=":material/refresh:",
    key="refresh",
    width="stretch",
):
    books_changed()

# One search for every book without a cover: Google Books, then Open Library
if find.button(
    t("covers.find_all", lang),
    icon=":material/image_search:",
    key="find_covers",
    width="stretch",
):
    try:
        with st.spinner(t("covers.searching", lang)):
            result = api.find_missing_covers()
    except api.ApiError as exc:
        show_load_error(exc, lang)
    else:
        books_changed()
        if result.checked == 0:
            flash(t("covers.none_missing", lang))
        else:
            flash(t("covers.found_all", lang, **result.model_dump()))
        st.rerun()

books = load_or_stop(lang, load_books)

if not books:
    st.info(
        t("empty.body", lang), title=t("empty.title", lang), icon=":material/menu_book:"
    )
    st.page_link("views/add_book.py", label=t("empty.add", lang), icon=":material/add:")
    st.stop()

# persist_state: the filters keep their values while an error hides them
labels = STATUS_LABELS[lang]
filters = st.container(key="filters")
search, status_filter = filters.columns([2, 3], vertical_alignment="bottom")
text = search.text_input(
    t("filter.search", lang),
    placeholder=t("filter.search.placeholder", lang),
    key="search",
    persist_state="page",
)
statuses = status_filter.pills(
    t("filter.status", lang),
    options=list(labels),
    format_func=labels.__getitem__,
    selection_mode="multi",
    key="statuses",
    persist_state="page",
)

shown = filter_books(books, statuses, text)
st.caption(t("filter.count", lang, shown=len(shown), total=len(books)))

if not shown:
    st.info(
        t("nomatch.body", lang),
        title=t("nomatch.title", lang),
        icon=":material/search_off:",
    )
    st.stop()

finished = t("column.finished", lang)
with st.container(key="list"):
    for book in shown:
        done = book.finished_at
        with st.container(key=f"row_{book.id}"):
            st.html(
                book_row(
                    book,
                    labels[book.status],
                    stars(book.rating),
                    series_label(book),
                    f"{finished} {nice_date(done, lang)}" if done else "",
                )
            )
            st.page_link(
                "views/book.py",
                label=t("shelf.open", lang),
                query_params={"id": str(book.id)},
            )
