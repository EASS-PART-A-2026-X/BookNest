"""What the book form sends, and the backend's 422 in plain words.

No Streamlit and no HTTP here, so every rule is easy to test. The rules mirror
the backend (backend/app/schemas.py), which stays the one that decides.
"""

import re
from datetime import date
from typing import Any

from api import Book, FieldError, Status
from genres import genre_code
from i18n import Lang, t

# Every field the form edits, in form order
FIELDS = (
    "title",
    "author",
    "genre",
    "status",
    "rating",
    "review",
    "started_at",
    "finished_at",
    "series_name",
    "series_position",
    "cover_url",
)
FINISHED_ONLY = {"rating", "review", "finished_at"}
STARTED = {Status.READING, Status.FINISHED}  # books that can have a start date


def allowed_fields(status: Status) -> set[str]:
    """The fields that make sense for a book with this status."""
    fields = set(FIELDS)
    if status != Status.FINISHED:
        fields -= FINISHED_ONLY
    if status not in STARTED:
        fields.discard("started_at")
    return fields


def clean(value: Any) -> Any:
    """Trim text; an empty box means 'no value'."""
    if isinstance(value, str):
        value = value.strip()
        return value or None
    return value


def form_book(values: dict[str, Any]) -> dict[str, Any]:
    """Every form field, cleaned; a field hidden for the status is None."""
    status = Status(values["status"])
    shown = allowed_fields(status)
    return {name: clean(values.get(name)) if name in shown else None for name in FIELDS}


def book_payload(values: dict[str, Any], language: str) -> dict[str, Any]:
    """The body of a POST: only fields with a value, in the chosen language."""
    book = {
        name: value for name, value in form_book(values).items() if value is not None
    }
    return book | {"language": language}


def changed_fields(original: Book, values: dict[str, Any]) -> dict[str, Any]:
    """The body of a PATCH: only what changed. A cleared field is sent as None,
    which the backend reads as 'remove it'."""
    before = {name: getattr(original, name) for name in FIELDS}
    # a genre saved as free text ("Fantasy") is the list's "fantasy": no change
    before["genre"] = genre_code(original.genre)
    return {
        name: value
        for name, value in form_book(values).items()
        if value != before.get(name)
    }


# Rules about the whole book, in the backend's words -> a text key
RULES = [
    (re.compile(r"(\w+) is allowed only for finished books"), "rule.finished_only"),
    (re.compile(r"started_at is allowed only for reading"), "rule.started_only"),
    (re.compile(r"finished_at must not be before started_at"), "rule.date_order"),
    (re.compile(r"series_position requires series_name"), "rule.position_needs_series"),
    (re.compile(r"must not be in the future"), "rule.not_in_future"),
    (re.compile(r"cannot be null"), "error.missing"),
]
# pydantic error types -> a text key; ctx values fill its placeholders
TYPES = {
    "missing": "error.missing",
    "string_too_short": "error.empty",
    "string_too_long": "error.too_long",
    "less_than_equal": "error.at_most",
    "greater_than_equal": "error.at_least",
    "int_type": "error.whole_number",
    "int_parsing": "error.whole_number",
    "enum": "error.unknown_choice",
}


def field_label(name: str, lang: Lang) -> str:
    try:
        return t(f"field.{name}", lang)
    except KeyError:
        return name  # a field this frontend does not know yet: its API name


def error_text(error: FieldError, lang: Lang) -> str:
    """One problem in words, without the field name."""
    for pattern, key in RULES:
        match = pattern.search(error.message)
        if match:
            # a rule may name its field, e.g. "rating is allowed only for ..."
            named = (match.group(1) if pattern.groups else None) or error.field or ""
            return t(key, lang, field=field_label(named, lang))
    type_key = TYPES.get(error.type)
    if type_key is not None:
        try:
            return t(type_key, lang, **error.ctx)
        except KeyError:  # the ctx lacks a value the text needs
            pass
    return error.message  # unknown: the backend's own words, never nothing


def error_lines(errors: list[FieldError], lang: Lang) -> list[str]:
    """Markdown lines, e.g. '**Rating:** must be at most 5'."""
    lines = []
    for error in errors:
        text = error_text(error, lang)
        if error.field is None:
            lines.append(text)
        else:
            lines.append(f"**{field_label(error.field, lang)}:** {text}")
    return lines


# --- the quick buttons of the book card and the "Reading now" shelf ---


def start_payload(values: dict[str, Any], language: str, today: date) -> dict[str, Any]:
    """ "I started a new book": a POST body for a book I'm reading since today.
    A position without a series is dropped (the backend would refuse it)."""
    book = {name: clean(values.get(name)) for name in ("title", "author", "genre")}
    series = clean(values.get("series_name"))
    if series is not None:
        book["series_name"] = series
        book["series_position"] = values.get("series_position")
    book |= {"status": Status.READING, "started_at": today, "language": language}
    return {name: value for name, value in book.items() if value is not None}


def start_changes(today: date) -> dict[str, Any]:
    """ "Start reading" on a book I wanted to read: a PATCH body."""
    return {"status": Status.READING, "started_at": today}


def finish_changes(
    book: Book, rating: int, review: str | None, today: date
) -> dict[str, Any]:
    """ "I finished it" (or a new rating and review for a finished book): a PATCH
    body. A finish date already there is kept; an empty review is removed."""
    changes: dict[str, Any] = {"rating": rating, "review": clean(review)}
    if book.status != Status.FINISHED:
        changes["status"] = Status.FINISHED
    if book.finished_at is None:
        changes["finished_at"] = today
    return changes
