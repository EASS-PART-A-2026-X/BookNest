"""The book list every page shares, and short messages that outlive a page switch.

Streamlit only: the HTTP calls stay in api.py.
"""

import streamlit as st

import api
from i18n import Lang, t

FLASH = "flash"  # session_state key: a message for the next run


@st.cache_data(ttl=30, show_spinner=False)
def load_books(language: str) -> list[api.Book]:
    # One cached list per language. Errors are not cached, so a reload after
    # the server is back works at once
    return api.list_books(language)


def books_changed() -> None:
    """After any add, edit or delete: every page reads the list fresh."""
    load_books.clear()


def load_or_stop(lang: Lang) -> list[api.Book]:
    """The books, or a clear message and the end of this page run."""
    try:
        with st.spinner(t("library.loading", lang)):
            return load_books(lang)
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
    st.toast(message, icon="🎉" if celebrate else "✅")
    if celebrate:
        st.balloons()
