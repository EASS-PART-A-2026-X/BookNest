"""Choose a book's cover: search (the title and author to start with, any text
after), see each cover with the book it belongs to, and save the right one.
The current cover can also be removed, which brings back the drawn cover.

A search may find covers of other books: that is why each one shows its title
and author, and nothing is saved until the user picks. Streamlit only; the
HTTP calls stay in api.py.
"""

import re
from html import escape

import streamlit as st
import streamlit.components.v1 as components

import api
from analytics import track
from book_form import refill_edit_form, show_save_error
from books_data import books_changed, flash
from i18n import Lang, t

OPEN = "cover_picker"  # session_state: the id of the book whose picker is open
SCROLL = "cover_picker_scroll"  # session_state: how often it was asked to open
COLUMNS = 4

# Opening the picker moves the page down to it, once. A fixed script with no
# data in it, in a tiny frame of the page's own address: it finds the picker in
# the page around it, waiting a moment for it to be drawn
SCROLL_SCRIPT = (
    "<script>(function(){const doc=window.parent.document;let n=0;"
    "const go=()=>{const el=doc.querySelector('.st-key-cover_picker');"
    "if(el){el.scrollIntoView({behavior:'smooth',block:'start'});return;}"
    "if(n++<40){setTimeout(go,50);}};go();})();</script>"
)


def open_picker(book: api.Book) -> None:
    st.session_state[OPEN] = book.id
    # a new number each time: the frame is drawn anew and runs again, even when
    # the picker is already open (the same frame twice would not run twice)
    st.session_state[SCROLL] = st.session_state.get(SCROLL, 0) + 1
    st.session_state[query_key(book)] = f"{book.title} {book.author}"


def close_picker() -> None:
    st.session_state.pop(OPEN, None)


def is_open(book: api.Book) -> bool:
    return st.session_state.get(OPEN) == book.id


def query_key(book: api.Book) -> str:
    return f"cover-q-{book.id}"


def pending_key(book: api.Book) -> str:
    # a new search text for the box, set before the box is drawn on the next
    # run (a widget's value can't change once it is on the page)
    return f"cover-q-next-{book.id}"


HEBREW = re.compile(r"[\u0590-\u05FF]")


def search_in_english(book: api.Book, lang: Lang) -> None:
    """When a Hebrew search finds nothing: a box for the English name. Its
    covers are listed like any others, and the chosen one is saved to this
    (Hebrew) book."""
    with st.form(key="picker_english", border=False):
        st.caption(t("picker.english.hint", lang))
        box, go = st.columns([5, 1], vertical_alignment="bottom")
        english = box.text_input(
            t("picker.english", lang),
            placeholder=t("picker.english.placeholder", lang),
            key=f"cover-en-{book.id}",
        )
        sent = go.form_submit_button(
            t("picker.english.go", lang), icon=":material/translate:", width="stretch"
        )
    if sent and english.strip():
        st.session_state[pending_key(book)] = english.strip()
        st.rerun()


def thumb(url: str, title: str, author: str, source: str) -> str:
    """One cover to choose from, with the book it belongs to."""
    who = " · ".join(part for part in (author, source) if part)
    return (
        '<figure class="pick">'
        f'<img src="{escape(url)}" alt="{escape(title)}" loading="lazy" '
        'referrerpolicy="no-referrer">'
        f"<figcaption><b>{escape(title)}</b><small>{escape(who)}</small>"
        "</figcaption></figure>"
    )


def save_cover(book: api.Book, url: str | None, lang: Lang) -> None:
    """PATCH the book's cover (None removes it), then show the book fresh."""
    try:
        api.update_book(book.id, {"cover_url": url})
    except api.ApiError as exc:
        show_save_error(exc, lang, {})
        return
    books_changed()
    track("book_updated", fields=["cover_url"], lang=lang)
    # the form shows the new link, so a later Save does not send the old one
    refill_edit_form(book.id)
    st.session_state.pop(OPEN, None)
    key = "picker.saved" if url else "picker.removed"
    flash(t(key, lang, title=book.title))
    st.rerun()


@st.cache_data(ttl=600, show_spinner=False)
def search(query: str) -> list[api.CoverChoice]:
    # the same search twice (a rerun, a second look) asks the server once
    return api.search_covers(query)


def cover_picker(book: api.Book, lang: Lang) -> None:
    shown = f"{SCROLL}-shown"
    if st.session_state.get(SCROLL, 0) != st.session_state.get(shown, 0):
        st.session_state[shown] = st.session_state[SCROLL]
        components.html(f"<!-- {st.session_state[SCROLL]} -->{SCROLL_SCRIPT}", height=0)
    with st.container(key="cover_picker", border=True):
        head, close = st.columns([5, 1], vertical_alignment="center")
        head.subheader(t("picker.title", lang))
        if close.button(t("picker.close", lang), key="picker_close", width="stretch"):
            st.session_state.pop(OPEN, None)
            st.rerun()

        if book.cover_url:
            now, remove = st.columns([1, 4], vertical_alignment="center")
            now.html(thumb(book.cover_url, t("picker.current", lang), "", ""))
            if remove.button(
                t("picker.remove", lang),
                icon=":material/hide_image:",
                key="picker_remove",
            ):
                save_cover(book, None, lang)

        if pending_key(book) in st.session_state:
            st.session_state[query_key(book)] = st.session_state.pop(pending_key(book))

        with st.form(key="picker_search", border=False):
            box, go = st.columns([5, 1], vertical_alignment="bottom")
            query = box.text_input(
                t("picker.search", lang),
                key=query_key(book),
                help=t("picker.search.help", lang),
            )
            go.form_submit_button(
                t("picker.go", lang), icon=":material/search:", width="stretch"
            )

        if not query.strip():
            return
        try:
            with st.spinner(t("picker.searching", lang)):
                choices = search(query.strip())
        except api.ApiError as exc:
            show_save_error(exc, lang, {})
            return
        if not choices:
            st.info(t("picker.none", lang), icon=":material/image_not_supported:")
            if HEBREW.search(query):
                search_in_english(book, lang)
            return

        st.caption(t("picker.hint", lang))
        for start in range(0, len(choices), COLUMNS):
            row = st.columns(COLUMNS)
            for column, (i, choice) in zip(
                row, enumerate(choices[start : start + COLUMNS], start), strict=False
            ):
                column.html(
                    thumb(choice.url, choice.title, choice.author, choice.source)
                )
                current = choice.url == book.cover_url
                if column.button(
                    t("picker.current" if current else "picker.use", lang),
                    key=f"picker_use_{i}",
                    disabled=current,
                    width="stretch",
                ):
                    save_cover(book, choice.url, lang)
