"""Library: every book, with a status filter and a search box."""

import streamlit as st

import api
from filters import STATUS_LABELS, filter_books, series_label, stars


@st.cache_data(ttl=30, show_spinner="Loading your books…")
def load_books() -> list[api.Book]:
    # Errors are not cached, so a reload after the server is back works at once
    return api.list_books()


title, refresh = st.columns([5, 1], vertical_alignment="bottom")
title.title("My library")
if refresh.button("Refresh", icon=":material/refresh:", width="stretch"):
    load_books.clear()

try:
    books = load_books()
except api.BackendUnavailable:
    st.error(
        f"No reply from {api.backend_url()}. After a quiet spell the server sleeps "
        "and needs up to a minute to wake up: wait a moment, then press "
        "**Refresh**. Running it yourself? Check that the backend is running.",
        title="Can't reach the BookNest server",
        icon=":material/cloud_off:",
    )
    st.stop()
except api.ApiError:
    st.error(
        "The server sent an answer this page could not use. Try **Refresh** in a "
        "moment; if it keeps happening, check the backend log.",
        title="Something went wrong on the server",
        icon=":material/error:",
    )
    st.stop()

if not books:
    st.info(
        "Your library is empty. To try BookNest with six demo books, start the "
        "backend with `SEED_DEMO_DATA=1`.",
        title="No books yet",
        icon=":material/menu_book:",
    )
    st.stop()

# persist_state: the filters keep their values while an error hides them
search, status_filter = st.columns([2, 3], vertical_alignment="bottom")
text = search.text_input(
    "Search", placeholder="Title, author or series", key="search", persist_state="page"
)
statuses = status_filter.pills(
    "Status",
    options=list(STATUS_LABELS),
    format_func=lambda status: STATUS_LABELS[status],
    selection_mode="multi",
    key="statuses",
    persist_state="page",
)

shown = filter_books(books, statuses, text)
st.caption(f"Showing {len(shown)} of {len(books)} books")

if not shown:
    st.info(
        "No book matches this search and status. Clear the search box or the "
        "status buttons to see every book.",
        title="No matches",
        icon=":material/search_off:",
    )
    st.stop()

rows = [
    {
        "Title": book.title,
        "Author": book.author,
        "Status": STATUS_LABELS[book.status],
        "Rating": stars(book.rating),
        "Series": series_label(book),
        "Finished": book.finished_at,
    }
    for book in shown
]
st.dataframe(
    rows,
    hide_index=True,
    width="stretch",
    placeholder="—",  # an empty cell, instead of "None"
    column_config={"Finished": st.column_config.DateColumn(format="D MMM YYYY")},
)
