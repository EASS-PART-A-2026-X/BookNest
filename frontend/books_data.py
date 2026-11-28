"""The book list every page shares, and short messages that outlive a page switch.

Streamlit only: the HTTP calls stay in api.py.
"""

from collections.abc import Callable

import streamlit as st

import api
from analytics import current_page, track
from i18n import Lang, t

FLASH = "flash"  # session_state key: a message for the next run


@st.cache_data(ttl=30, show_spinner=False)
def load_books(language: str) -> list[api.Book]:
    # One cached list per language. Errors are not cached, so a reload after
    # the server is back works at once
    return api.list_books(language)


@st.cache_data(ttl=30, show_spinner=False)
def load_series(language: str) -> list[api.SeriesSummary]:
    return api.list_series(language)


@st.cache_data(ttl=30, show_spinner=False)
def load_authors(language: str) -> list[api.AuthorStats]:
    return api.list_authors(language)


def books_changed() -> None:
    """After any add, edit or delete: every page reads its data fresh, since a
    change to one book can change a series and the statistics too."""
    load_books.clear()
    load_series.clear()
    load_authors.clear()


def load_or_stop[T](lang: Lang, loader: Callable[[str], T]) -> T:
    """What `loader` reads, or a clear message and the end of this page run."""
    try:
        with st.spinner(t("library.loading", lang)):
            return loader(lang)
    except api.ApiError as exc:
        show_load_error(exc, lang)
    st.stop()


def show_load_error(exc: api.ApiError, lang: Lang) -> None:
    """The right words for each way a read can fail."""
    if isinstance(exc, api.ServerWaking):  # before BackendUnavailable: a subclass
        key, icon = "error.waking", ":material/bedtime:"
    elif isinstance(exc, api.BackendUnavailable):
        key, icon = "error.unavailable", ":material/cloud_off:"
    elif isinstance(exc, api.ServerError):
        key, icon = "error.bug", ":material/bug_report:"
    else:  # a reply in a shape we can't use
        key, icon = "error.server", ":material/error:"
    track("error_shown", kind=key.removeprefix("error."), page=current_page())
    st.error(
        t(f"{key}.body", lang, url=api.backend_url()),
        title=t(f"{key}.title", lang),
        icon=icon,
    )


def flash(message: str, *, celebrate: bool = False) -> None:
    """Show `message` on the next run, which may be another page."""
    st.session_state[FLASH] = (message, celebrate)


def show_flash() -> None:
    if FLASH not in st.session_state:
        return
    message, celebrate = st.session_state.pop(FLASH)
    st.toast(
        message, icon=":material/celebration:" if celebrate else ":material/check:"
    )
    if celebrate:
        st.balloons()
