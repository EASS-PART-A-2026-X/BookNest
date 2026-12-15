# Testing strategy for analytics.py and the events the pages send.
#   off:      no key -> no client is made and nothing is sent
#   on:       the key and the US host reach PostHog; GeoIP off | the visitor id
#             is the same for every event of a session, new for a new session
#   privacy:  a property not on the list (a title) is dropped
#   log:      says once whether it is on and the host, never the key | PostHog's
#             own errors reach the log
#   safety:   an unknown event name raises (a typo fails a test) | PostHog
#             failing breaks nothing
#   pages:    a page is counted once, not on every rerun | a shelf arrow click
#             | adding a book (no title sent) | editing (field names only)
#             | "Start reading" | the server down -> error_shown "unavailable"
import logging
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import analytics
from tests.conftest import book_json, refuse

APP = str(Path(__file__).parent.parent / "streamlit_app.py")


@pytest.fixture
def session(monkeypatch):
    """A plain dict as the session, for tests outside a Streamlit run."""
    state: dict[str, object] = {}
    monkeypatch.setattr(analytics, "_session", lambda: state)
    return state


# --- the module ---


def test_without_a_key_nothing_is_made_or_sent(session, monkeypatch):
    made = []
    monkeypatch.setattr(analytics, "Posthog", lambda *a, **k: made.append(a))

    analytics.track("book_deleted", lang="en")

    assert analytics.client() is None
    assert made == []


def test_with_a_key_events_go_to_the_us_host(session, posthog):
    analytics.track("book_deleted", lang="en")

    [(key, options)] = posthog.made
    assert key == "phc_test"
    assert options["host"] == "https://us.i.posthog.com"
    assert options["disable_geoip"] is True
    assert posthog.names() == ["book_deleted"]


@pytest.fixture
def logged(caplog):
    """What analytics writes to the log."""
    caplog.set_level(logging.INFO, logger="booknest.analytics")
    return caplog


def test_the_log_says_once_that_analytics_is_off(session, logged):
    analytics.track("book_deleted", lang="en")
    analytics.track("book_started", lang="en")

    assert logged.messages == ["PostHog: off, no POSTHOG_API_KEY"]


def test_the_log_says_once_where_events_go_never_the_key(session, posthog, logged):
    analytics.track("book_deleted", lang="en")
    analytics.track("book_started", lang="en")

    assert logged.messages == ["PostHog: on, sending to https://us.i.posthog.com"]
    assert "phc_test" not in logged.text


def test_posthog_errors_reach_the_log():
    for name in ("booknest.analytics", "posthog"):
        logger = logging.getLogger(name)
        assert logger.handlers, f"{name} has no handler: its errors would be lost"
    assert logging.getLogger("posthog").getEffectiveLevel() <= logging.ERROR


def test_one_visitor_id_per_session(session, posthog, monkeypatch):
    analytics.track("book_deleted", lang="en")
    analytics.track("book_started", lang="en")
    first, second = (visitor for _, visitor, _ in posthog.events)
    assert first == second

    monkeypatch.setattr(analytics, "_session", lambda: {})  # another visitor
    analytics.track("book_deleted", lang="en")
    assert posthog.events[-1][1] != first


def test_properties_not_on_the_list_are_dropped(session, posthog):
    analytics.track("book_added", source="form", lang="en", title="My diary")

    assert posthog.last("book_added") == {"source": "form", "lang": "en"}


def test_an_unknown_event_is_a_bug(session):
    with pytest.raises(ValueError, match="unknown analytics event"):
        analytics.track("book_addded")


def test_posthog_failing_breaks_nothing(session, posthog, caplog):
    posthog.fail = True

    analytics.track("book_deleted", lang="en")  # no exception

    assert "could not send book_deleted" in caplog.text


# --- what the pages send ---


def open_app(page=None, language="English", **params):
    at = AppTest.from_file(APP, default_timeout=30)
    at.query_params["lang"] = language
    for name, value in params.items():
        at.query_params[name] = value
    at.run()
    if page:
        at.switch_page(page).run()
    assert not at.exception, at.exception
    return at


def test_a_page_is_counted_once_not_on_every_rerun(fake_backend, posthog):
    at = open_app()
    at.run()
    at.run()

    assert posthog.names().count("page_viewed") == 1
    assert posthog.last("page_viewed") == {"page": "home", "lang": "en"}


def test_moving_to_another_page_counts_it(fake_backend, posthog):
    open_app("views/statistics.py")

    pages = [p["page"] for e, _, p in posthog.events if e == "page_viewed"]
    assert pages == ["home", "statistics"]


def test_shelf_arrow_is_counted(fake_backend, posthog):
    fake_backend.books = [book_json(n, f"Book {n}") for n in range(1, 11)]
    at = open_app()

    at.button(key="case_next_0").click().run()

    assert posthog.last("shelf_turned") == {"direction": "next"}


def test_adding_a_book_sends_no_title(fake_backend, posthog):
    at = open_app("views/add_book.py")
    at.text_input(key="add-0-title").input("My secret diary")
    at.text_input(key="add-0-author").input("Me")

    [save] = [b for b in at.button if b.label == "Add to library"]
    save.click().run()

    sent = posthog.last("book_added")
    assert set(sent) == {"source", "status", "lang"}  # the status the server saved
    assert (sent["source"], sent["lang"]) == ("form", "en")
    assert "My secret diary" not in str(posthog.events)


def test_editing_sends_field_names_only(fake_backend, posthog):
    fake_backend.books = [book_json(1, "Dune", rating=3)]
    at = open_app("views/book.py", id="1")
    at.button(key="edit_all").click().run()
    at.text_input(key="edit-1-title").input("Dune Messiah")

    at.button(key="save").click().run()

    assert posthog.last("book_updated") == {"fields": ["title"], "lang": "en"}
    assert "Messiah" not in str(posthog.events)


def test_start_reading_is_counted(fake_backend, posthog):
    fake_backend.books = [book_json(2, "Wanted", status="want_to_read")]
    at = open_app("views/book.py", id="2")

    at.button(key="book_start").click().run()

    assert posthog.last("book_started") == {"lang": "en"}


def test_server_down_counts_the_error(fake_backend, posthog):
    fake_backend.fail = refuse

    open_app()

    assert posthog.last("error_shown") == {"kind": "unavailable", "page": "home"}
