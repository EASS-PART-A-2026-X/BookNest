# Testing strategy for the Library page, run in-process with Streamlit's AppTest
# against the fake backend in conftest.py (no server, no browser).
#   list:     the books are shown, with labels and stars | the count
#   empty:    empty library -> what to do first | no match -> how to clear the filter
#   filter:   search box | status buttons
#   failures: server down -> next step, no traceback | bad reply -> clear message
#             | Refresh after the server is back shows the books
from pathlib import Path

import httpx
from streamlit.testing.v1 import AppTest

from api import Status
from tests.conftest import book_json, refuse

APP = str(Path(__file__).parent.parent / "streamlit_app.py")


def run_app():
    # The first run imports pandas and friends, which can take a few seconds
    at = AppTest.from_file(APP, default_timeout=30).run()
    assert not at.exception, at.exception  # never a traceback on screen
    return at


def shown_titles(at):
    return list(at.dataframe[0].value["Title"])


def callouts(elements):
    return [(e.title, e.value) for e in elements]


def demo(fake_backend):
    fake_backend.books = [
        book_json(1, "The Final Empire", rating=4, series_name="Mistborn"),
        book_json(
            2, "The Name of the Wind", author="Patrick Rothfuss", status="reading"
        ),
    ]


# --- list ---


def test_books_are_listed(fake_backend):
    demo(fake_backend)

    at = run_app()

    table = at.dataframe[0].value
    assert list(table["Title"]) == ["The Final Empire", "The Name of the Wind"]
    assert list(table["Status"]) == ["Finished", "Reading"]
    assert table["Rating"][0] == "★★★★☆"
    assert at.caption[0].value == "Showing 2 of 2 books"


# --- empty ---


def test_empty_library_says_what_to_do_first(fake_backend):
    at = run_app()

    [(title, body)] = callouts(at.info)
    assert title == "No books yet"
    assert "SEED_DEMO_DATA=1" in body
    assert len(at.dataframe) == 0


def test_no_match_says_how_to_clear_the_filter(fake_backend):
    demo(fake_backend)
    at = run_app()

    at.text_input(key="search").input("dune").run()

    [(title, body)] = callouts(at.info)
    assert title == "No matches"
    assert "Clear the search box" in body
    assert at.caption[0].value == "Showing 0 of 2 books"


# --- filter ---


def test_search_box_filters_the_list(fake_backend):
    demo(fake_backend)
    at = run_app()

    at.text_input(key="search").input("rothfuss").run()

    assert shown_titles(at) == ["The Name of the Wind"]


def test_status_buttons_filter_the_list(fake_backend):
    demo(fake_backend)
    at = run_app()

    at.pills(key="statuses").set_value([Status.READING]).run()

    assert shown_titles(at) == ["The Name of the Wind"]


# --- failures ---


def test_server_down_shows_a_next_step(fake_backend):
    fake_backend.fail = refuse

    at = run_app()

    [(title, body)] = callouts(at.error)
    assert title == "Can't reach the BookNest server"
    assert "Check that the backend is running" in body
    assert "wake up" in body  # the deployed server may just be asleep
    assert len(at.dataframe) == 0


def test_bad_reply_shows_a_clear_message(fake_backend):
    fake_backend.fail = lambda request: httpx.Response(200, json={"oops": True})

    at = run_app()

    [(title, _)] = callouts(at.error)
    assert title == "Something went wrong on the server"


def test_refresh_after_the_server_is_back_shows_the_books(fake_backend):
    fake_backend.fail = refuse
    at = run_app()
    assert at.error

    fake_backend.fail = None
    demo(fake_backend)
    at.button[0].click().run()

    assert not at.error
    assert shown_titles(at) == ["The Final Empire", "The Name of the Wind"]


def test_filters_survive_a_server_outage(fake_backend):
    # The filters are hidden while the error shows; after Refresh they must come
    # back with the same values the list is filtered by, not look empty
    demo(fake_backend)
    at = run_app()
    at.text_input(key="search").input("rothfuss").run()
    at.pills(key="statuses").set_value([Status.READING]).run()

    fake_backend.fail = refuse
    at.button[0].click().run()
    assert at.error
    fake_backend.fail = None
    at.button[0].click().run()

    assert at.text_input(key="search").value == "rothfuss"
    assert at.pills(key="statuses").value == [Status.READING]
    assert shown_titles(at) == ["The Name of the Wind"]
