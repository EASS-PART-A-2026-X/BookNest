# Testing strategy for the Library page, run in-process with Streamlit's AppTest
# against the fake backend in conftest.py (no server, no browser).
#   list:     a row per book, with its status label and stars | the count
#             | each row opens its book card
#   empty:    empty library -> what to do first | no match -> how to clear the filter
#   filter:   search box | status buttons
#   covers:   "Find missing covers" -> how many found, the covers show | every
#             book has one -> says so | server down -> a message, no traceback
#   failures: server down -> next step, no traceback | bad reply -> clear message
#             | asleep (503 the whole wake window) -> "waking up" | 500 -> a bug
#             | the browser is asked to wake the API (BACKEND_URL/health)
#             | Refresh after the server is back shows the books
#   language: Hebrew by default, right to left | one library: every book, in
#             either language, shows in both, and the button switches only the
#             texts | English has no RTL style | the URL chooses English
#             | errors in Hebrew
# Most tests run in English (?lang=English); the language tests cover Hebrew.
import re
from pathlib import Path

import httpx
from streamlit.testing.v1 import AppTest

from api import Status
from i18n import RTL_STYLE
from tests.conftest import book_json, refuse, replies

APP = str(Path(__file__).parent.parent / "streamlit_app.py")


def run_app(language="English"):
    # The first run imports pandas and friends, which can take a few seconds
    at = AppTest.from_file(APP, default_timeout=30)
    if language is not None:  # None: no ?lang= in the URL, as on a first visit
        at.query_params["lang"] = language
    at.run()
    # The home page is the shelf of covers; All books (the list) has its own page
    at.switch_page("views/library.py").run()
    assert not at.exception, at.exception  # never a traceback on screen
    return at


def rows(at):
    return [e.value for e in at.html if 'class="brow"' in e.value]


def match_in(pattern, html):
    match = re.search(pattern, html)
    assert match is not None, html
    return match.group(1)


def shown_titles(at):
    return [match_in(r"<h3>(.*?)</h3>", row) for row in rows(at)]


def shown_statuses(at):
    return [match_in(r'class="tag[^"]*"[^>]*>(.*?)<', row) for row in rows(at)]


def has_rtl_style(at):
    return any(element.value == RTL_STYLE for element in at.html)


def callouts(elements):
    return [(e.title, e.value) for e in elements]


def demo(fake_backend):
    fake_backend.books = [
        book_json(1, "The Final Empire", rating=4, series_name="Mistborn"),
        book_json(
            2, "The Name of the Wind", author="Patrick Rothfuss", status="reading"
        ),
    ]


def mixed(fake_backend):
    """A library with books written in English and in Hebrew."""
    demo(fake_backend)
    fake_backend.books += [
        book_json(3, "האימפריה האחרונה", language="he", rating=4),
        book_json(4, "שם הרוח", language="he", status="reading"),
    ]


EVERY_TITLE = [
    "The Final Empire",
    "The Name of the Wind",
    "האימפריה האחרונה",
    "שם הרוח",
]


# --- list ---


def test_books_are_listed(fake_backend):
    demo(fake_backend)

    at = run_app()

    assert shown_titles(at) == ["The Final Empire", "The Name of the Wind"]
    assert shown_statuses(at) == ["Finished", "Reading"]
    assert "★★★★☆" in rows(at)[0] and "Mistborn" in rows(at)[0]
    assert at.caption[0].value == "Showing 2 of 2 books"


def test_each_row_opens_its_book_card(fake_backend):
    demo(fake_backend)

    at = run_app()

    links = [
        link.proto.query_string
        for link in at.get("page_link")
        if link.proto.page == "book"
    ]
    assert links == ["id=1", "id=2"]


# --- empty ---


def test_empty_library_says_what_to_do_first(fake_backend):
    at = run_app()

    [(title, body)] = callouts(at.info)
    assert title == "No books yet"
    assert "SEED_DEMO_DATA=1" in body
    assert not rows(at)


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


# --- covers ---

COVER = "https://books.google.com/books/content?id=abc&printsec=frontcover&img=1"


def test_find_missing_covers_saves_them_and_says_how_many(fake_backend):
    mixed(fake_backend)
    fake_backend.books[0]["cover_url"] = "https://example.com/has.jpg"
    fake_backend.covers = {3: COVER, 4: COVER}
    at = run_app()

    at.button(key="find_covers").click().run()

    assert [t.value for t in at.toast] == ["Found covers for 2 of 3 books without one"]
    assert fake_backend.sent("POST") == [{}]  # one request, no body
    hebrew_row = rows(at)[2]
    assert COVER.replace("&", "&amp;") in hebrew_row  # the new cover shows at once


def test_find_missing_covers_when_every_book_has_one(fake_backend):
    demo(fake_backend)
    for book in fake_backend.books:
        book["cover_url"] = "https://example.com/has.jpg"
    at = run_app()

    at.button(key="find_covers").click().run()

    assert [t.value for t in at.toast] == ["Every book already has a cover"]


def test_find_missing_covers_with_the_server_down(fake_backend):
    demo(fake_backend)
    at = run_app()
    fake_backend.fail = refuse

    at.button(key="find_covers").click().run()

    assert not at.exception
    assert at.error[0].title == "Can't reach the BookNest server"


# --- failures ---


def test_server_down_shows_a_next_step(fake_backend):
    fake_backend.fail = refuse

    at = run_app()

    [(title, body)] = callouts(at.error)
    assert title == "Can't reach the BookNest server"
    assert "Check that the backend is running" in body
    assert "wake up" in body  # the deployed server may just be asleep
    assert not rows(at)


def test_bad_reply_shows_a_clear_message(fake_backend):
    fake_backend.fail = lambda request: httpx.Response(200, json={"oops": True})

    at = run_app()

    [(title, _)] = callouts(at.error)
    assert title == "Something went wrong on the server"


def test_sleeping_server_says_it_is_waking_up(fake_backend):
    fake_backend.fail = lambda request: httpx.Response(503, text="<html>…</html>")

    at = run_app()

    [(title, body)] = callouts(at.error)
    assert title == "The server is still waking up"
    assert "Refresh" in body
    assert fake_backend.pauses  # it waited for the server before giving up


def test_server_that_wakes_shows_the_books_without_an_error(fake_backend):
    demo(fake_backend)
    fake_backend.fail = replies(503, 503)

    at = run_app()

    assert not at.error
    assert shown_titles(at) == ["The Final Empire", "The Name of the Wind"]


def test_server_bug_500_has_its_own_message(fake_backend):
    fake_backend.fail = lambda request: httpx.Response(500, text="Internal Error")

    at = run_app()

    [(title, body)] = callouts(at.error)
    assert title == "The server hit an error"
    assert "bug" in body


def wake_images(at):
    return [element.value for element in at.html if "<img" in element.value]


def test_browser_is_asked_to_wake_the_api(fake_backend, monkeypatch):
    # On Render only a request from outside wakes the sleeping API, so the page
    # makes the visitor's browser load BACKEND_URL/health, even while the
    # server-side requests fail
    monkeypatch.setenv("BACKEND_URL", "https://api.example.test/")
    fake_backend.fail = lambda request: httpx.Response(502, text="<h1>502</h1>")

    at = run_app()

    wake = '<img src="https://api.example.test/health" alt="" hidden>'
    assert wake_images(at) == [wake]
    [(title, _)] = callouts(at.error)  # and the page still says why it waits
    assert title == "The server is still waking up"


def test_refresh_after_the_server_is_back_shows_the_books(fake_backend):
    fake_backend.fail = refuse
    at = run_app()
    assert at.error

    fake_backend.fail = None
    demo(fake_backend)
    at.button(key="refresh").click().run()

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
    at.button(key="refresh").click().run()
    assert at.error
    fake_backend.fail = None
    at.button(key="refresh").click().run()

    assert at.text_input(key="search").value == "rothfuss"
    assert at.pills(key="statuses").value == [Status.READING]
    assert shown_titles(at) == ["The Name of the Wind"]


# --- language ---


def test_hebrew_is_the_default(fake_backend):
    mixed(fake_backend)

    at = run_app(language=None)

    assert at.title[0].value == "כל הספרים"
    assert has_rtl_style(at)
    assert shown_titles(at) == EVERY_TITLE  # English books too: one library
    assert shown_statuses(at) == ["נקרא", "בקריאה", "נקרא", "בקריאה"]
    assert at.caption[0].value == "מוצגים 4 מתוך 4 ספרים"
    assert "language" not in fake_backend.requests[0].url.params


def test_language_button_switches_only_the_texts(fake_backend):
    mixed(fake_backend)
    at = run_app(language=None)

    at.segmented_control(key="lang").set_value("en").run()

    assert at.title[0].value == "All books"
    # (AppTest lists st.html only on a first run, so the RTL style is checked in
    # test_english_from_the_url_has_no_rtl_style and in the browser)
    assert shown_titles(at) == EVERY_TITLE  # the same books, as they were written
    assert shown_statuses(at) == ["Finished", "Reading", "Finished", "Reading"]
    assert all("language" not in r.url.params for r in fake_backend.requests)


def test_english_from_the_url_has_no_rtl_style(fake_backend):
    demo(fake_backend)

    at = run_app()

    assert at.segmented_control(key="lang").value == "en"
    assert at.title[0].value == "All books"
    assert not has_rtl_style(at)


def test_empty_library_in_hebrew(fake_backend):
    at = run_app(language=None)

    [(title, body)] = callouts(at.info)
    assert title == "אין עדיין ספרים"
    assert "SEED_DEMO_DATA=1" in body


def test_server_down_message_in_hebrew(fake_backend):
    fake_backend.fail = refuse

    at = run_app(language=None)

    [(title, body)] = callouts(at.error)
    assert title == "אין חיבור לשרת של BookNest"
    assert "רענון" in body
