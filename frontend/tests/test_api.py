# Testing strategy for api.py (the fake backend is in conftest.py).
#   list:     books parsed into models | empty library | every page, not just the first
#             | both languages, never a language filter, on every page
#   failures: refused / timed out -> BackendUnavailable | not JSON -> BadResponse
#             | wrong shape -> BadResponse | 500 -> ServerError, not retried
#   waking:   502/503 then 200 -> books, after short pauses | still 503 after the
#             wake window -> ServerWaking | odd replies are logged with their code
#   series/authors: parsed, both languages | wrong shape -> BadResponse
#   config:   BACKEND_URL from the environment, trailing slash removed
#   writes:   create, update, delete succeed | dates sent as text | 422 -> InvalidInput
#             with fields | rule about the whole book has no field | 409 -> Conflict
#             | 404 -> NotFound | refused -> BackendUnavailable | 422 in an
#             unexpected shape -> BadResponse | a reply that is not a book
#             | a write is never sent twice | reply lost after a write (timeout,
#             502) -> OutcomeUnknown | never connected -> BackendUnavailable
from datetime import date

import httpx
import pytest

import api
from tests.conftest import (
    answer,
    author_json,
    book_json,
    lose_reply,
    refuse,
    replies,
    series_json,
)

# --- list ---


def test_list_books_parses_books(fake_backend):
    fake_backend.books = [book_json(1, "Mistborn", status="reading", rating=None)]

    [book] = api.list_books()

    assert book.title == "Mistborn"
    assert book.status is api.Status.READING


def test_list_books_empty_library(fake_backend):
    assert api.list_books() == []


def test_list_books_reads_every_page(fake_backend):
    count = api.PAGE_SIZE * 2 + 1  # two full pages and one short one
    fake_backend.books = [book_json(i) for i in range(1, count + 1)]

    books = api.list_books()

    assert [b.id for b in books] == list(range(1, count + 1))
    assert len(fake_backend.requests) == 3


def test_list_books_gets_both_languages_on_every_page(fake_backend):
    # one library: the language button changes the site's words, not the books
    fake_backend.books = [book_json(i, language="he") for i in range(1, 102)]
    fake_backend.books.append(book_json(500, "English book"))

    books = api.list_books()

    assert len(books) == 102
    assert {book.language for book in books} == {api.Language.HE, api.Language.EN}
    assert len(fake_backend.requests) == 2
    assert all("language" not in r.url.params for r in fake_backend.requests)


def test_list_books_ignores_unknown_new_fields(fake_backend):
    fake_backend.books = [book_json(1, cover_url="https://example.com/c.jpg")]

    assert api.list_books()[0].id == 1


# --- failures ---


def test_refused_connection_is_backend_unavailable(fake_backend):
    fake_backend.fail = refuse

    with pytest.raises(api.BackendUnavailable):
        api.list_books()


def test_timeout_is_backend_unavailable(fake_backend):
    def time_out(request):
        raise httpx.ReadTimeout("timed out", request=request)

    fake_backend.fail = time_out

    with pytest.raises(api.BackendUnavailable):
        api.list_books()


def test_reply_that_is_not_json_is_bad_response(fake_backend):
    fake_backend.fail = lambda request: httpx.Response(200, text="<html>hi</html>")

    with pytest.raises(api.BadResponse):
        api.list_books()


def test_reply_with_wrong_shape_is_bad_response(fake_backend):
    fake_backend.fail = lambda request: httpx.Response(200, json={"books": []})

    with pytest.raises(api.BadResponse):
        api.list_books()


def test_book_missing_a_field_is_bad_response(fake_backend):
    broken = book_json(1)
    del broken["title"]
    fake_backend.books = [broken]

    with pytest.raises(api.BadResponse):
        api.list_books()


def test_500_is_a_server_error_and_not_retried(fake_backend):
    fake_backend.fail = lambda request: httpx.Response(
        500, text="Internal Server Error"
    )

    with pytest.raises(api.ServerError):
        api.list_books()

    assert len(fake_backend.requests) == 1  # a bug does not fix itself by waiting


# --- waking ---


def test_get_retries_while_the_server_wakes(fake_backend):
    fake_backend.books = [book_json(1, "Mistborn")]
    fake_backend.fail = replies(503, 502)

    [book] = api.list_books()

    assert book.title == "Mistborn"
    assert len(fake_backend.requests) == 3
    assert fake_backend.pauses == [2, 4]


def test_get_gives_up_after_the_wake_window(fake_backend):
    fake_backend.fail = answer(503, {"detail": "waking"})

    with pytest.raises(api.ServerWaking):
        api.list_books()

    assert sum(fake_backend.pauses) <= api.WAKE_WINDOW
    assert len(fake_backend.requests) == len(api.WAKE_DELAYS) + 1


def test_refused_then_up_is_retried(fake_backend):
    fake_backend.fail = replies(refuse)

    assert api.list_books() == []
    assert len(fake_backend.requests) == 2


def test_odd_reply_is_logged_with_its_code(fake_backend, caplog):
    fake_backend.fail = lambda request: httpx.Response(
        503, headers={"x-render-routing": "hibernate-wake-error"}, text="asleep"
    )

    with pytest.raises(api.ServerWaking):
        api.list_books()

    line = caplog.records[0].getMessage()
    assert "GET /books -> 503" in line
    assert "hibernate-wake-error" in line
    assert "asleep" in line


# --- series and authors ---


def test_list_series_parses_and_gets_both_languages(fake_backend):
    fake_backend.series = [
        series_json("Mistborn", 1, 3, next_to_read=book_json(2, "Two")),
        series_json("הערפילאים", 1, 3, language="he"),
    ]

    mistborn, hebrew = api.list_series()

    assert mistborn.name == "Mistborn"
    assert mistborn.next_to_read is not None
    assert mistborn.next_to_read.title == "Two"
    assert hebrew.name == "הערפילאים"
    assert "language" not in fake_backend.requests[0].url.params


def test_list_authors_parses(fake_backend):
    fake_backend.authors = [author_json(1, "Brandon Sanderson", is_favorite=True)]

    [author] = api.list_authors()

    assert author.is_favorite


def test_series_in_the_wrong_shape_is_bad_response(fake_backend):
    fake_backend.fail = lambda request: httpx.Response(200, json={"series": []})

    with pytest.raises(api.BadResponse):
        api.list_series()


# --- config ---


def test_backend_url_from_environment(monkeypatch):
    monkeypatch.setenv("BACKEND_URL", "https://booknest-api.example.com/")

    assert api.backend_url() == "https://booknest-api.example.com"


def test_backend_url_default(monkeypatch):
    monkeypatch.delenv("BACKEND_URL", raising=False)

    assert api.backend_url() == "http://localhost:8000"


# --- writes ---


def test_create_book_returns_the_saved_book(fake_backend):
    book = api.create_book(
        {"title": "Dune", "author": "Frank Herbert", "finished_at": date(2026, 1, 17)}
    )

    assert (book.id, book.title) == (1, "Dune")
    [body] = fake_backend.sent("POST")
    assert body["finished_at"] == "2026-01-17"  # dates travel as text


def test_update_book_sends_only_the_changes(fake_backend):
    fake_backend.books = [book_json(3, "Dune", rating=3)]

    book = api.update_book(3, {"rating": 5, "review": None})

    assert book.rating == 5
    assert fake_backend.sent("PATCH") == [{"rating": 5, "review": None}]


def test_delete_book(fake_backend):
    fake_backend.books = [book_json(3, "Dune")]

    api.delete_book(3)

    assert fake_backend.books == []


def test_422_becomes_invalid_input_with_fields(fake_backend):
    fake_backend.fail = answer(
        422,
        {
            "detail": [
                {
                    "loc": ["body", "rating"],
                    "msg": "Input should be less than or equal to 5",
                    "type": "less_than_equal",
                    "ctx": {"le": 5},
                },
                {
                    "loc": ["body"],
                    "msg": "Value error, finished_at must not be before started_at",
                    "type": "value_error",
                },
            ]
        },
    )

    with pytest.raises(api.InvalidInput) as caught:
        api.create_book({"title": "Dune"})

    rating, rule = caught.value.errors
    assert (rating.field, rating.type, rating.ctx) == (
        "rating",
        "less_than_equal",
        {"le": 5},
    )
    assert rule.field is None  # a rule about the whole book


def test_422_in_an_unexpected_shape_is_bad_response(fake_backend):
    fake_backend.fail = answer(422, {"detail": "nope"})

    with pytest.raises(api.BadResponse):
        api.create_book({"title": "Dune"})


def test_409_becomes_conflict(fake_backend):
    fake_backend.fail = answer(409, {"detail": "Position 1 in series 'X' is taken"})

    with pytest.raises(api.Conflict, match="Position 1"):
        api.update_book(1, {"series_position": 1})


def test_404_becomes_not_found(fake_backend):
    with pytest.raises(api.NotFound):
        api.update_book(99, {"rating": 5})
    with pytest.raises(api.NotFound):
        api.delete_book(99)


def test_refused_write_is_backend_unavailable(fake_backend):
    fake_backend.fail = refuse

    with pytest.raises(api.BackendUnavailable):
        api.create_book({"title": "Dune"})


def test_write_reply_that_is_not_a_book_is_bad_response(fake_backend):
    fake_backend.fail = answer(201, {"ok": True})

    with pytest.raises(api.BadResponse):
        api.create_book({"title": "Dune"})


def test_write_is_never_sent_twice(fake_backend):
    fake_backend.fail = replies(503)

    with pytest.raises(api.ApiError):
        api.create_book({"title": "Dune", "author": "Frank Herbert"})

    assert len(fake_backend.requests) == 1
    assert fake_backend.pauses == []


@pytest.mark.parametrize("lost", [lose_reply, 502, 504])
def test_lost_reply_after_a_write_says_outcome_unknown(fake_backend, lost):
    fake_backend.fail = replies(lost)

    with pytest.raises(api.OutcomeUnknown):
        api.create_book({"title": "Dune", "author": "Frank Herbert"})


def test_write_that_never_connected_saved_nothing(fake_backend):
    fake_backend.fail = refuse

    with pytest.raises(api.BackendUnavailable) as caught:
        api.update_book(1, {"rating": 5})

    assert not isinstance(caught.value, api.OutcomeUnknown)
    assert len(fake_backend.requests) == 1  # a write is never sent twice
