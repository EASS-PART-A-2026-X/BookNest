# Testing strategy for forms.py.
#   fields:  finished shows rating, review and both dates | reading: start date only
#            | want_to_read and unreleased: no dates, no rating
#   POST:    hidden fields are dropped | empty text is no value | the language is added
#   PATCH:   only changes | a cleared field is sent as None | no change -> {}
#            | a field hidden by a new status is cleared
#   422:     field named in both languages | a rule with no field | a rule that
#            names its field | numbers from ctx | unknown type keeps the server words
#            | unknown field keeps its API name
#   quick:   a new book is reading since today, empty text dropped, a position
#            without a series dropped | "start reading" sets status and date
#            | "finished": status, rating, review, today's date, but an existing
#            finish date is kept; an empty review is sent as None; a finished
#            book keeps its status out of the PATCH
from datetime import date

import pytest

from api import Book, FieldError, Status
from forms import (
    allowed_fields,
    book_payload,
    changed_fields,
    error_lines,
    finish_changes,
    start_changes,
    start_payload,
)
from tests.conftest import book_json


def form(**values):
    """What the form returns for a finished book, with these values changed."""
    base = {
        "title": "Dune",
        "author": "Frank Herbert",
        "genre": "",
        "status": Status.FINISHED,
        "rating": None,
        "review": "",
        "started_at": None,
        "finished_at": None,
        "series_name": "",
        "series_position": None,
    }
    return base | values


# --- fields ---


@pytest.mark.parametrize(
    ("status", "rating", "started", "finished"),
    [
        (Status.FINISHED, True, True, True),
        (Status.READING, False, True, False),
        (Status.WANT_TO_READ, False, False, False),
        (Status.UNRELEASED, False, False, False),
    ],
)
def test_fields_follow_the_status(status, rating, started, finished):
    shown = allowed_fields(status)
    assert ("rating" in shown, "review" in shown) == (rating, rating)
    assert ("started_at" in shown, "finished_at" in shown) == (started, finished)


# --- POST ---


def test_payload_drops_fields_hidden_for_the_status():
    values = form(status=Status.WANT_TO_READ, rating=5, review="Great")

    payload = book_payload(values, "en")

    assert "rating" not in payload
    assert "review" not in payload


def test_empty_text_is_no_value_and_text_is_trimmed():
    payload = book_payload(form(title="  Dune  ", genre="   "), "en")

    assert payload["title"] == "Dune"
    assert "genre" not in payload


def test_payload_is_in_the_chosen_language():
    payload = book_payload(form(rating=4, finished_at=date(2026, 1, 17)), "he")

    assert payload == {
        "title": "Dune",
        "author": "Frank Herbert",
        "status": Status.FINISHED,
        "rating": 4,
        "finished_at": date(2026, 1, 17),
        "language": "he",
    }


# --- PATCH ---


def original(**fields):
    return Book.model_validate(book_json(7, "Dune", author="Frank Herbert", **fields))


def test_changed_fields_only_changes():
    assert changed_fields(original(rating=3), form(rating=5)) == {"rating": 5}


def test_cleared_field_is_sent_as_none():
    book = original(genre="Science fiction")

    assert changed_fields(book, form(genre="  ")) == {"genre": None}


def test_no_change_is_empty():
    book = original(rating=4, review="Sand")

    assert changed_fields(book, form(rating=4, review="Sand")) == {}


def test_a_field_hidden_by_the_new_status_is_cleared():
    # finished -> reading: the rating must go, or the backend refuses the book
    book = original(rating=4, started_at="2026-01-01")
    values = form(status=Status.READING, started_at=date(2026, 1, 1))

    assert changed_fields(book, values) == {"status": Status.READING, "rating": None}


# --- 422 ---


def test_error_lines_name_the_field_in_both_languages():
    errors = [
        FieldError("rating", "less_than_equal", "Input should be <= 5", {"le": 5})
    ]

    assert error_lines(errors, "en") == ["**Rating:** must be at most 5"]
    assert error_lines(errors, "he") == ["**דירוג:** חייב להיות לכל היותר 5"]


def test_empty_title_in_words():
    errors = [FieldError("title", "string_too_short", "too short", {"min_length": 1})]

    assert error_lines(errors, "he") == ["**שם הספר:** לא יכול להיות ריק"]


def test_rule_about_the_whole_book_has_no_field_prefix():
    message = "Value error, finished_at must not be before started_at"
    errors = [FieldError(None, "value_error", message)]

    assert error_lines(errors, "en") == [
        "The finish date can't be before the start date"
    ]


def test_rule_that_names_its_field():
    message = "Value error, rating is allowed only for finished books"
    errors = [FieldError(None, "value_error", message)]

    assert error_lines(errors, "he") == ["דירוג: אפשר רק לספר שכבר נקרא"]


def test_future_date_in_words():
    message = "Value error, must not be in the future"
    errors = [FieldError("finished_at", "value_error", message)]

    assert error_lines(errors, "en") == ["**Finished:** can't be in the future"]


def test_unknown_error_type_keeps_the_server_message():
    errors = [FieldError("title", "brand_new_type", "Something new went wrong")]

    assert error_lines(errors, "en") == ["**Title:** Something new went wrong"]


def test_unknown_field_keeps_its_api_name():
    errors = [FieldError("cover_url", "url_parsing", "Input should be a valid URL")]

    assert error_lines(errors, "he") == ["**cover_url:** Input should be a valid URL"]


# --- the quick buttons ---

TODAY = date(2026, 11, 25)


def test_new_book_is_reading_since_today():
    values = {
        "title": " Piranesi ",
        "author": "Susanna Clarke",
        "genre": "",
        "series_name": "",
        "series_position": 2,  # no series: dropped
    }

    assert start_payload(values, "en", TODAY) == {
        "title": "Piranesi",
        "author": "Susanna Clarke",
        "status": Status.READING,
        "started_at": TODAY,
        "language": "en",
    }


def test_new_book_keeps_its_series_and_position():
    values = {"title": "T", "author": "A", "series_name": "S", "series_position": 2}

    payload = start_payload(values, "he", TODAY)

    assert payload["series_name"] == "S" and payload["series_position"] == 2
    assert payload["language"] == "he"


def test_start_reading_sets_status_and_date():
    assert start_changes(TODAY) == {"status": Status.READING, "started_at": TODAY}


def test_finishing_a_book_sets_everything():
    reading = Book.model_validate(book_json(1, status="reading"))

    assert finish_changes(reading, 4, " Lovely ", TODAY) == {
        "status": Status.FINISHED,
        "rating": 4,
        "review": "Lovely",
        "finished_at": TODAY,
    }


def test_finishing_keeps_an_existing_finish_date():
    done = Book.model_validate(book_json(1, finished_at="2026-01-17", rating=3))

    changes = finish_changes(done, 5, "", TODAY)

    assert changes == {"rating": 5, "review": None}  # no status, no new date
