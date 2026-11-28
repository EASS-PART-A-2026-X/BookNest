# Testing strategy for the home page (AppTest).
#   numbers: read this year (and in all), reading now, average, active series
#   hero:    the illustration | "Back to my story" opens the book I'm reading
#            now, with its review window | reading nothing -> start a new book
#   shelf:   "All" shows every book, as covers | each tab only its books, with
#            counts | "want" includes unreleased | the tab lives in ?shelf= and
#            keeps ?lang= | an unknown ?shelf= falls back to "All" | sort order
#            | each cover links to its book card | an empty tab -> next step
#   states:  empty library -> next step | server down | Hebrew
from pathlib import Path

from streamlit.testing.v1 import AppTest

from tests.conftest import book_json, refuse, series_json

APP = str(Path(__file__).parent.parent / "streamlit_app.py")


def open_home(language="English", shelf=None):
    at = AppTest.from_file(APP, default_timeout=30)
    if language is not None:
        at.query_params["lang"] = language
    if shelf is not None:
        at.query_params["shelf"] = shelf
    at.run()
    assert not at.exception, at.exception
    return at


def demo(fake_backend, language="en"):
    fake_backend.books = [
        book_json(
            1,
            "The Final Empire",
            rating=5,
            finished_at="2026-01-17",
            created_at="2026-01-01T10:00:00Z",
            language=language,
        ),
        book_json(
            2,
            "Elantris",
            rating=3,
            finished_at="2025-08-30",
            created_at="2026-01-05T10:00:00Z",
            language=language,
        ),
        book_json(3, "The Well of Ascension", status="reading", language=language),
        book_json(4, "The Hero of Ages", status="want_to_read", language=language),
        book_json(5, "The Doors of Stone", status="unreleased", language=language),
    ]
    fake_backend.series = [
        series_json(
            "Mistborn", 1, 3, next_to_read=fake_backend.books[2], language=language
        ),
    ]


def covers(at):
    return [e.value for e in at.html if 'class="tile"' in e.value]


def tabs(at):
    return list(at.segmented_control(key="shelf_tab").options)


def callouts(elements):
    return [(e.title, e.value) for e in elements]


# --- numbers and hero ---


def test_home_shows_the_numbers(fake_backend):
    demo(fake_backend)

    at = open_home()

    assert at.title[0].value == "My library"
    numbers = {m.label: m.value for m in at.metric}
    assert numbers["Average rating"] == "4.0"  # (5 + 3) / 2
    assert numbers["Reading now"] == "1"
    [this_year] = [m for m in at.metric if m.label == "Read this year"]
    assert this_year.delta == "In all: 2"
    assert "Read this year" in numbers
    assert "Active series: **Mistborn**" in [c.value for c in at.caption]
    assert "1 of 3 read" in str(at.get("progress")[0].proto.text)


def hero_link(at):
    return [
        (link.label, link.proto.page, link.proto.query_string)
        for link in at.get("page_link")
        if "write=1" in link.proto.query_string
    ]


def test_home_has_the_hero(fake_backend):
    demo(fake_backend)

    at = open_home()

    [hero] = [e.value for e in at.html if 'class="hero' in e.value]
    assert "/app/static/library.jpg" in hero and "One more page." in hero


def test_back_to_my_story_opens_the_book_i_am_reading(fake_backend):
    demo(fake_backend)

    at = open_home()

    assert hero_link(at) == [("Back to my story", "book", "id=3&write=1")]


def test_back_to_my_story_picks_the_latest_started_book(fake_backend):
    demo(fake_backend)
    fake_backend.books.append(
        book_json(6, "Warbreaker", status="reading", started_at="2026-11-01")
    )
    fake_backend.books[2]["started_at"] = "2026-10-01"

    at = open_home()

    assert hero_link(at)[0][2] == "id=6&write=1"


def test_reading_nothing_offers_to_start_a_book(fake_backend):
    fake_backend.books = [book_json(1, "Done")]

    at = open_home()

    assert not hero_link(at)
    assert "I started a new book" in [b.label for b in at.button]


# --- the shelf ---


def test_all_tab_shows_every_book_as_a_cover(fake_backend):
    demo(fake_backend)

    at = open_home()

    assert at.segmented_control(key="shelf_tab").value == "all"
    assert len(covers(at)) == 5


def test_tabs_show_their_counts(fake_backend):
    demo(fake_backend)

    at = open_home()

    # unreleased counts as still ahead
    assert tabs(at) == ["All 5", "Reading 1", "Read 2", "Want to read 2"]


def test_a_tab_shows_only_its_books_and_keeps_the_language(fake_backend):
    demo(fake_backend)
    at = open_home()

    at.segmented_control(key="shelf_tab").set_value("finished").run()

    shown = covers(at)
    assert len(shown) == 2
    assert "The Final Empire" in " ".join(shown) and "Elantris" in " ".join(shown)
    assert at.query_params["shelf"] == "finished"
    assert at.query_params["lang"] == "English"


def test_want_tab_includes_unreleased_books(fake_backend):
    demo(fake_backend)

    at = open_home(shelf="want")

    shown = " ".join(covers(at))
    assert "The Hero of Ages" in shown and "The Doors of Stone" in shown
    assert "tag dashed" in shown  # unreleased looks different


def test_unknown_shelf_falls_back_to_all(fake_backend):
    demo(fake_backend)

    at = open_home(shelf="nonsense")

    assert at.segmented_control(key="shelf_tab").value == "all"
    assert len(covers(at)) == 5


def test_shelf_can_be_sorted_by_title(fake_backend):
    demo(fake_backend)
    at = open_home(shelf="finished")

    at.selectbox(key="order").set_value("title").run()

    shown = covers(at)
    assert "Elantris" in shown[0] and "The Final Empire" in shown[1]


def test_newest_book_comes_first(fake_backend):
    demo(fake_backend)

    at = open_home(shelf="finished")

    shown = covers(at)
    assert "Elantris" in shown[0]  # added after The Final Empire


def test_each_cover_links_to_its_book_card(fake_backend):
    demo(fake_backend)

    at = open_home(shelf="finished")

    links = [
        (link.proto.page, link.proto.query_string)
        for link in at.get("page_link")
        if link.proto.page == "book" and "write" not in link.proto.query_string
    ]
    assert sorted(links) == [("book", "id=1"), ("book", "id=2")]


def test_empty_tab_points_to_adding_a_book(fake_backend):
    fake_backend.books = [book_json(1, "Done")]

    at = open_home(shelf="reading")

    [(title, _)] = callouts(at.info)
    assert title == "No books here yet"
    assert not covers(at)


# --- states ---


def test_empty_home_points_to_adding_a_book(fake_backend):
    at = open_home()

    assert at.info[0].value.startswith("The shelf is still empty")
    assert not covers(at)


def test_home_with_the_server_down_says_what_to_do(fake_backend):
    fake_backend.fail = refuse

    at = open_home()

    [(title, _)] = callouts(at.error)
    assert title == "Can't reach the BookNest server"
    assert not covers(at)


def test_home_in_hebrew(fake_backend):
    demo(fake_backend, language="he")

    at = open_home(language=None)

    assert at.title[0].value == "הספרייה שלי"
    assert tabs(at)[1] == "בקריאה 1"
    assert hero_link(at)[0][0] == "חוזרים לסיפור שלי"
    assert 'class="hero flip"' not in "".join(e.value for e in at.html)
