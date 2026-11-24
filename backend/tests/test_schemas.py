# Testing strategy for app/schemas.py — each input split into partitions:
#   text fields:   valid | padded with spaces | empty after trim | over the limit
#   rating:        1..5 | below 1 | above 5 | not a real int ("5", True)
#   status:        each rule's allowed statuses | the others | unknown value
#   dates:         past | future | finished before started | same day
#   series:        none | name only | name + position | position without name
#   extra fields:  absent | present (forbidden)
#   update:        empty | value | explicit null on a required field
#   reading_days:  both dates | a date missing
from datetime import date, datetime, timedelta

import pytest
from pydantic import ValidationError

from app.schemas import BookCreate, BookPublic, BookStatus, BookUpdate

TODAY = date.today()


def days_ago(n: int) -> date:
    return TODAY - timedelta(days=n)


def error_text(exc: pytest.ExceptionInfo[ValidationError]) -> str:
    return str(exc.value)


def error_fields(exc: pytest.ExceptionInfo[ValidationError]) -> set[str]:
    return {str(err["loc"][0]) for err in exc.value.errors() if err["loc"]}


# --- valid input ---


def test_minimal_book_gets_defaults():
    book = BookCreate(title="Dune", author="Frank Herbert")

    assert book.status == BookStatus.FINISHED
    assert book.rating is None
    assert book.series_name is None


def test_full_finished_book_is_valid():
    book = BookCreate(
        title="The Way of Kings",
        author="Brandon Sanderson",
        genre="Fantasy",
        status="finished",
        rating=5,
        review="Loved it.",
        started_at=days_ago(30),
        finished_at=days_ago(2),
        series_name="The Stormlight Archive",
        series_position=1,
    )

    assert book.rating == 5
    assert book.series_position == 1


def test_text_is_trimmed():
    book = BookCreate(title="  Dune  ", author=" Frank Herbert ")

    assert book.title == "Dune"
    assert book.author == "Frank Herbert"


# --- single-field rules ---


@pytest.mark.parametrize("title", ["", "   "])
def test_empty_title_is_rejected(title):
    with pytest.raises(ValidationError) as exc:
        BookCreate(title=title, author="A")

    assert error_fields(exc) == {"title"}


def test_too_long_title_is_rejected():
    with pytest.raises(ValidationError) as exc:
        BookCreate(title="x" * 201, author="A")

    assert error_fields(exc) == {"title"}


@pytest.mark.parametrize("rating", [0, 6, "5", True, 4.5])
def test_rating_outside_1_to_5_or_not_int_is_rejected(rating):
    with pytest.raises(ValidationError) as exc:
        BookCreate(title="T", author="A", rating=rating)

    assert error_fields(exc) == {"rating"}


def test_unknown_status_is_rejected():
    with pytest.raises(ValidationError) as exc:
        BookCreate(title="T", author="A", status="done")

    assert error_fields(exc) == {"status"}


def test_unknown_field_is_rejected():
    with pytest.raises(ValidationError) as exc:
        BookCreate(title="T", author="A", ratting=5)  # type: ignore[call-arg]  # on purpose

    assert error_fields(exc) == {"ratting"}


# --- cross-field rules ---


@pytest.mark.parametrize("status", ["reading", "want_to_read", "unreleased"])
def test_rating_only_for_finished_books(status):
    with pytest.raises(ValidationError) as exc:
        BookCreate(title="T", author="A", status=status, rating=4)

    assert "rating is allowed only for finished books" in error_text(exc)


def test_review_only_for_finished_books():
    with pytest.raises(ValidationError) as exc:
        BookCreate(title="T", author="A", status="want_to_read", review="Great")

    assert "review is allowed only for finished books" in error_text(exc)


def test_finished_at_only_for_finished_books():
    with pytest.raises(ValidationError) as exc:
        BookCreate(title="T", author="A", status="reading", finished_at=days_ago(1))

    assert "finished_at is allowed only for finished books" in error_text(exc)


def test_reading_book_may_have_started_at():
    book = BookCreate(title="T", author="A", status="reading", started_at=days_ago(3))

    assert book.started_at == days_ago(3)


@pytest.mark.parametrize("status", ["want_to_read", "unreleased"])
def test_started_at_only_for_reading_or_finished(status):
    with pytest.raises(ValidationError) as exc:
        BookCreate(title="T", author="A", status=status, started_at=days_ago(1))

    assert "started_at is allowed only for reading or finished books" in error_text(exc)


def test_finished_before_started_is_rejected():
    with pytest.raises(ValidationError) as exc:
        BookCreate(
            title="T", author="A", started_at=days_ago(1), finished_at=days_ago(5)
        )

    assert "finished_at must not be before started_at" in error_text(exc)


@pytest.mark.parametrize("field", ["started_at", "finished_at"])
def test_future_date_is_rejected(field):
    with pytest.raises(ValidationError) as exc:
        BookCreate(title="T", author="A", **{field: TODAY + timedelta(days=1)})

    assert error_fields(exc) == {field}


def test_series_position_requires_series_name():
    with pytest.raises(ValidationError) as exc:
        BookCreate(title="T", author="A", series_position=2)

    assert "series_position requires series_name" in error_text(exc)


# --- update ---


def test_empty_update_is_valid():
    assert BookUpdate().model_dump(exclude_unset=True) == {}


def test_update_keeps_only_sent_fields():
    update = BookUpdate(rating=4, genre=None)

    assert update.model_dump(exclude_unset=True) == {"rating": 4, "genre": None}


@pytest.mark.parametrize("field", ["title", "author", "status"])
def test_update_rejects_null_on_required_field(field):
    with pytest.raises(ValidationError) as exc:
        BookUpdate(**{field: None})

    assert error_fields(exc) == {field}


def test_update_rejects_unknown_field():
    with pytest.raises(ValidationError) as exc:
        BookUpdate(ratting=5)  # type: ignore[call-arg]  # on purpose

    assert error_fields(exc) == {"ratting"}


# --- public output ---


def public_book(**dates) -> BookPublic:
    now = datetime.now()
    return BookPublic(
        id=1, title="T", author="A", created_at=now, updated_at=now, **dates
    )


def test_reading_days_counts_both_ends():
    assert (
        public_book(started_at=days_ago(0), finished_at=days_ago(0)).reading_days == 1
    )
    assert (
        public_book(started_at=days_ago(9), finished_at=days_ago(0)).reading_days == 10
    )


def test_reading_days_is_none_without_both_dates():
    assert public_book(finished_at=days_ago(1)).reading_days is None


def test_reading_days_is_in_the_output():
    assert "reading_days" in public_book().model_dump()
