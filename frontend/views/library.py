"""Library: every book in the chosen language, with a status filter and a search box."""

import streamlit as st

from books_data import books_changed, load_books, load_or_stop, show_flash
from filters import filter_books, series_label, stars
from i18n import STATUS_LABELS, Lang, t

lang: Lang = st.session_state["lang"]  # set by the language button in streamlit_app.py
show_flash()  # a message left by the last action, e.g. "'Dune' was added"


title, refresh = st.columns([5, 1], vertical_alignment="bottom")
title.title(t("library.title", lang))
if refresh.button(
    t("library.refresh", lang), icon=":material/refresh:", width="stretch"
):
    books_changed()

books = load_or_stop(lang, load_books)

if not books:
    st.info(
        t("empty.body", lang), title=t("empty.title", lang), icon=":material/menu_book:"
    )
    st.page_link("views/add_book.py", label=t("empty.add", lang), icon=":material/add:")
    st.stop()

# persist_state: the filters keep their values while an error hides them
labels = STATUS_LABELS[lang]
search, status_filter = st.columns([2, 3], vertical_alignment="bottom")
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
rows = [
    {
        t("column.title", lang): book.title,
        t("column.author", lang): book.author,
        t("column.status", lang): labels[book.status],
        t("column.rating", lang): stars(book.rating),
        t("column.series", lang): series_label(book),
        finished: book.finished_at,
    }
    for book in shown
]
columns = list(rows[0])
st.dataframe(
    rows,
    hide_index=True,
    width="stretch",
    placeholder="—",  # an empty cell, instead of "None"
    # Hebrew reads from the right: the title column goes last, at the right edge
    column_order=columns[::-1] if lang == "he" else columns,
    # The short columns stay narrow, so the title fits in a small window too
    column_config={
        t("column.status", lang): st.column_config.TextColumn(width="small"),
        t("column.rating", lang): st.column_config.TextColumn(width="small"),
        t("column.series", lang): st.column_config.TextColumn(width="small"),
        finished: st.column_config.DateColumn(format=t("date.format", lang)),
    },
)
