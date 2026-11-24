# Testing strategy for api.py (the fake backend is in conftest.py).
#   list:     books parsed into models | empty library | every page, not just the first
#             | only the chosen language is asked for, on every page
#   failures: refused / timed out -> BackendUnavailable | not JSON -> BadResponse
#             | wrong shape -> BadResponse | other status -> ApiError
#   config:   BACKEND_URL from the environment, trailing slash removed
import httpx
import pytest

import api
from tests.conftest import book_json, refuse

# --- list ---


def test_list_books_parses_books(fake_backend):
    fake_backend.books = [book_json(1, "Mistborn", status="reading", rating=None)]

    [book] = api.list_books("en")

    assert book.title == "Mistborn"
    assert book.status is api.Status.READING


def test_list_books_empty_library(fake_backend):
    assert api.list_books("en") == []


def test_list_books_reads_every_page(fake_backend):
    count = api.PAGE_SIZE * 2 + 1  # two full pages and one short one
    fake_backend.books = [book_json(i) for i in range(1, count + 1)]

    books = api.list_books("en")

    assert [b.id for b in books] == list(range(1, count + 1))
    assert len(fake_backend.requests) == 3


def test_list_books_asks_for_one_language_on_every_page(fake_backend):
    fake_backend.books = [book_json(i, language="he") for i in range(1, 102)]
    fake_backend.books.append(book_json(500, "English book"))

    books = api.list_books("he")

    assert len(books) == 101
    assert {book.language for book in books} == {api.Language.HE}
    assert [r.url.params["language"] for r in fake_backend.requests] == ["he", "he"]


def test_list_books_ignores_unknown_new_fields(fake_backend):
    fake_backend.books = [book_json(1, cover_url="https://example.com/c.jpg")]

    assert api.list_books("en")[0].id == 1


# --- failures ---


def test_refused_connection_is_backend_unavailable(fake_backend):
    fake_backend.fail = refuse

    with pytest.raises(api.BackendUnavailable):
        api.list_books("en")


def test_timeout_is_backend_unavailable(fake_backend):
    def time_out(request):
        raise httpx.ReadTimeout("timed out", request=request)

    fake_backend.fail = time_out

    with pytest.raises(api.BackendUnavailable):
        api.list_books("en")


def test_reply_that_is_not_json_is_bad_response(fake_backend):
    fake_backend.fail = lambda request: httpx.Response(200, text="<html>hi</html>")

    with pytest.raises(api.BadResponse):
        api.list_books("en")


def test_reply_with_wrong_shape_is_bad_response(fake_backend):
    fake_backend.fail = lambda request: httpx.Response(200, json={"books": []})

    with pytest.raises(api.BadResponse):
        api.list_books("en")


def test_book_missing_a_field_is_bad_response(fake_backend):
    broken = book_json(1)
    del broken["title"]
    fake_backend.books = [broken]

    with pytest.raises(api.BadResponse):
        api.list_books("en")


def test_server_error_is_api_error(fake_backend):
    fake_backend.fail = lambda request: httpx.Response(
        500, text="Internal Server Error"
    )

    with pytest.raises(api.ApiError) as caught:
        api.list_books("en")

    assert not isinstance(caught.value, api.BackendUnavailable)


# --- config ---


def test_backend_url_from_environment(monkeypatch):
    monkeypatch.setenv("BACKEND_URL", "https://booknest-api.example.com/")

    assert api.backend_url() == "https://booknest-api.example.com"


def test_backend_url_default(monkeypatch):
    monkeypatch.delenv("BACKEND_URL", raising=False)

    assert api.backend_url() == "http://localhost:8000"
