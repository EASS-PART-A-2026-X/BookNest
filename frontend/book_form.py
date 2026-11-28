"""The book form, shared by the Add and Edit pages, and how a failed save is shown.

Streamlit widgets only: what is sent is decided in forms.py, and sent by api.py.
"""

from datetime import date
from typing import Any

import streamlit as st

import api
from analytics import current_page, track
from api import Book, Status
from books_data import books_changed, show_load_error
from forms import allowed_fields, error_lines
from genres import genre_code, genre_label, genre_options
from i18n import STATUS_LABELS, Lang, t

OLDEST = date(1900, 1, 1)  # old reads have old dates; Streamlit's default is 10 years


EDIT_ROUNDS = "edit_rounds"  # session_state: book id -> how often its form was refilled


def edit_prefix(book_id: int) -> str:
    """The widget keys of a book's edit form. A new round gives new widgets,
    filled fresh from the server: a widget keeps what the browser holds for
    its key, even after the book changed on the server."""
    rounds = st.session_state.get(EDIT_ROUNDS, {})
    n = rounds.get(book_id, 0)
    return f"edit-{book_id}" if n == 0 else f"edit-{book_id}-r{n}"


def refill_edit_form(book_id: int) -> None:
    """After a change made outside the form (a cover chosen or removed)."""
    rounds = st.session_state.setdefault(EDIT_ROUNDS, {})
    rounds[book_id] = rounds.get(book_id, 0) + 1


def book_form(lang: Lang, book: Book | None, prefix: str) -> dict[str, Any]:
    """Draw the form, filled from `book` (or empty), and return what it holds.

    `prefix` keeps each book's widgets apart, so choosing another book refills
    the form. Fields that do not fit the chosen status are not shown at all.
    The fields stand on a white card (.st-key-form_card in design.py).
    """
    with st.container(key="form_card"):
        return _fields(lang, book, prefix)


def _fields(lang: Lang, book: Book | None, prefix: str) -> dict[str, Any]:

    def key(name: str) -> str:
        return f"{prefix}-{name}"

    def label(name: str) -> str:
        return t(f"field.{name}", lang)

    date_format = "DD/MM/YYYY" if lang == "he" else "YYYY/MM/DD"
    labels = STATUS_LABELS[lang]
    values: dict[str, Any] = {}

    left, right = st.columns(2)
    values["title"] = left.text_input(
        label("title"), value=book.title if book else "", key=key("title")
    )
    values["author"] = right.text_input(
        label("author"), value=book.author if book else "", key=key("author")
    )
    values["status"] = st.segmented_control(
        label("status"),
        options=list(Status),
        format_func=labels.__getitem__,
        default=book.status if book else Status.FINISHED,
        required=True,
        key=key("status"),
    )
    shown = allowed_fields(values["status"])

    if "rating" in shown:
        st.markdown(label("rating"))
        stars = st.feedback(
            "stars",
            default=None if book is None or book.rating is None else book.rating - 1,
            key=key("rating"),
        )
        values["rating"] = None if stars is None else stars + 1  # 0-4 -> 1-5

    started, finished = st.columns(2)
    for column, name in ((started, "started_at"), (finished, "finished_at")):
        if name in shown:
            values[name] = column.date_input(
                label(name),
                value=getattr(book, name) if book else None,
                min_value=OLDEST,
                max_value=date.today(),
                format=date_format,
                key=key(name),
            )

    if "review" in shown:
        values["review"] = st.text_area(
            label("review"),
            value=(book.review or "") if book else "",
            placeholder=t("form.optional", lang),
            key=key("review"),
        )

    genre, series, position = st.columns([2, 2, 1])
    values["genre"] = genre_select(genre, label("genre"), book, lang, key("genre"))
    values["series_name"] = series.text_input(
        label("series_name"),
        value=(book.series_name or "") if book else "",
        placeholder=t("form.optional", lang),
        key=key("series_name"),
    )
    values["series_position"] = position.number_input(
        label("series_position"),
        min_value=1,
        max_value=100,
        step=1,
        value=book.series_position if book else None,
        key=key("series_position"),
    )
    values["cover_url"] = st.text_input(
        label("cover_url"),
        value=(book.cover_url or "") if book else "",
        placeholder=t("form.cover.placeholder", lang),
        help=t("form.cover.help", lang),
        key=key("cover_url"),
    )
    return values


# The kind of save error sent to analytics (no field names, no values)
SAVE_ERROR_KINDS: dict[type[api.ApiError], str] = {
    api.InvalidInput: "invalid",
    api.Conflict: "conflict",
    api.NotFound: "gone",
    api.OutcomeUnknown: "unknown_outcome",
    api.BackendUnavailable: "unavailable",
}


def genre_select(
    place: Any, label: str, book: Book | None, lang: Lang, key: str
) -> str | None:
    """The genre, chosen from the list (genres.py); empty means no genre."""
    current = genre_code(book.genre) if book else None
    options = genre_options(current)
    return place.selectbox(  # type: ignore[no-any-return]
        label,
        options=options,
        index=options.index(current) if current in options else None,
        format_func=lambda code: genre_label(code, lang) or code,
        placeholder=t("form.optional", lang),
        key=key,
    )


def show_save_error(exc: api.ApiError, lang: Lang, values: dict[str, Any]) -> None:
    """What went wrong, in words, with a next step. The form keeps its values."""
    kind = SAVE_ERROR_KINDS.get(type(exc))
    if kind is not None:  # other kinds are counted by show_load_error
        track("error_shown", kind=kind, page=current_page())
    if isinstance(exc, api.InvalidInput):
        lines = "\n".join(f"- {line}" for line in error_lines(exc.errors, lang))
        st.error(
            lines, title=t("save.invalid.title", lang), icon=":material/edit_note:"
        )
    elif isinstance(exc, api.Conflict):
        body = t(
            "save.conflict.body",
            lang,
            position=values.get("series_position"),
            series=values.get("series_name"),
        )
        st.error(body, title=t("save.conflict.title", lang), icon=":material/block:")
    elif isinstance(exc, api.NotFound):
        books_changed()  # the list still shows the book: read it again
        st.error(
            t("save.gone.body", lang),
            title=t("save.gone.title", lang),
            icon=":material/search_off:",
        )
    elif isinstance(exc, api.OutcomeUnknown):
        books_changed()  # if it was saved, the list must show it
        st.warning(
            t("save.unknown.body", lang),
            title=t("save.unknown.title", lang),
            icon=":material/help:",
        )
    elif isinstance(exc, api.BackendUnavailable):
        st.error(
            t("save.unavailable.body", lang, url=api.backend_url()),
            title=t("error.unavailable.title", lang),
            icon=":material/cloud_off:",
        )
    else:
        show_load_error(exc, lang)
