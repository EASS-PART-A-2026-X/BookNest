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
    except api.BackendUnavailable:
        st.error(
            t("error.unavailable.body", lang, url=api.backend_url()),
            title=t("error.unavailable.title", lang),
            icon=":material/cloud_off:",
        )
    except api.ApiError:
        st.error(
            t("error.server.body", lang),
            title=t("error.server.title", lang),
            icon=":material/error:",
        )
    st.stop()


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
