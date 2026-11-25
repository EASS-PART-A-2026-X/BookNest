# Testing strategy for the home page (the bookcase) and a shelf page (AppTest).
#   home:   the numbers | 5 gold books with their counts | a gold book opens its
#           page and keeps ?lang= | empty library -> next step | server down
#           | Hebrew
#   shelf:  only that shelf's books, as cards | "want" includes unreleased
#           | empty shelf -> next step | unknown ?shelf= -> back to the
#           bookcase | Hebrew
from pathlib import Path

from streamlit.testing.v1 import AppTest

from tests.conftest import book_json, refuse, series_json

APP = str(Path(__file__).parent.parent / "streamlit_app.py")


def open_home(language="English"):
    at = AppTest.from_file(APP, default_timeout=30)
    if language is not None:
        at.query_params["lang"] = language
    at.run()
    assert not at.exception, at.exception
    return at


def open_shelf(shelf, language="English"):
    at = AppTest.from_file(APP, default_timeout=30)
    if language is not None:
        at.query_params["lang"] = language
    at.query_params["shelf"] = shelf
    at.run()
    at.switch_page("views/shelf.py").run()
    assert not at.exception, at.exception
    return at


def demo(fake_backend, language="en"):
    fake_backend.books = [
        book_json(
            1, "The Final Empire", rating=5, finished_at="2026-01-17", language=language
        ),
        book_json(2, "Elantris", rating=3, finished_at="2025-08-30", language=language),
        book_json(3, "The Well of Ascension", status="reading", language=language),
        book_json(4, "The Hero of Ages", status="want_to_read", language=language),
        book_json(5, "The Doors of Stone", status="unreleased", language=language),
    ]
    fake_backend.series = [
        series_json(
            "Mistborn", 1, 3, next_to_read=fake_backend.books[2], language=language
        ),
    ]


def gold_books(at):
    return {b.key: b.label for b in at.button if b.key and b.key.startswith("nav_")}


def callouts(elements):
    return [(e.title, e.value) for e in elements]


# --- home ---


def test_home_shows_the_numbers(fake_backend):
    demo(fake_backend)

    at = open_home()

    assert at.title[0].value == "My library"
    numbers = {m.label: m.value for m in at.metric}
    assert numbers["Average rating"] == "4.0"  # (5 + 3) / 2
    assert "Read this year" in numbers
    assert "Active series: **Mistborn**" in [c.value for c in at.caption]
    assert "1 of 3 read" in str(at.get("progress")[0].proto.text)


def test_home_has_five_gold_books_with_counts(fake_backend):
    demo(fake_backend)

    at = open_home()

    assert gold_books(at) == {
        "nav_finished": "Books I read · 2",
        "nav_reading": "Reading now · 1",
        "nav_want": "Want to read · 2",  # unreleased counts as still ahead
        "nav_series": "My series · 1",
        "nav_stats": "Statistics · 2",
    }


def test_gold_book_opens_its_shelf_and_keeps_the_language(fake_backend):
    demo(fake_backend)
    at = open_home()

    at.button(key="nav_want").click().run()

    assert not at.exception, at.exception
    assert at.title[0].value == "Want to read"
    assert at.query_params["shelf"] == "want"
    assert at.query_params["lang"] == "English"


def test_gold_book_opens_the_series_page(fake_backend):
    demo(fake_backend)
    at = open_home()

    at.button(key="nav_series").click().run()

    assert at.title[0].value == "My series"
    assert at.query_params["lang"] == "English"


def test_empty_home_points_to_adding_a_book(fake_backend):
    at = open_home()

    assert at.info[0].value.startswith("The shelves are still empty")
    assert gold_books(at)["nav_finished"] == "Books I read · 0"


def test_home_with_the_server_down_says_what_to_do(fake_backend):
    fake_backend.fail = refuse

    at = open_home()

    [(title, _)] = callouts(at.error)
    assert title == "Can't reach the BookNest server"
    assert not gold_books(at)


def test_home_in_hebrew(fake_backend):
    demo(fake_backend, language="he")

    at = open_home(language=None)

    assert at.title[0].value == "הספרייה שלי"
    assert gold_books(at)["nav_reading"] == "בקריאה עכשיו · 1"


# --- a shelf page ---


def cards(at):
    return [e.value for e in at.html if 'class="book"' in e.value]


def test_shelf_shows_only_its_books(fake_backend):
    demo(fake_backend)

    at = open_shelf("finished")

    shown = cards(at)
    assert at.title[0].value == "Books I read"
    assert len(shown) == 2
    assert "The Final Empire" in shown[0] and "Elantris" in shown[1]


def test_want_shelf_includes_unreleased_books(fake_backend):
    demo(fake_backend)

    at = open_shelf("want")

    shown = " ".join(cards(at))
    assert "The Hero of Ages" in shown and "The Doors of Stone" in shown
    assert "chip dashed" in shown  # unreleased looks different


def test_empty_shelf_points_to_adding_a_book(fake_backend):
    fake_backend.books = [book_json(1, "Done")]

    at = open_shelf("reading")

    [(title, _)] = callouts(at.info)
    assert title == "No books here yet"
    assert not cards(at)


def test_unknown_shelf_goes_back_to_the_bookcase(fake_backend):
    demo(fake_backend)

    at = open_shelf("nonsense")

    assert at.title[0].value == "My library"


def test_shelf_in_hebrew(fake_backend):
    demo(fake_backend, language="he")

    at = open_shelf("reading", language=None)

    assert at.title[0].value == "בקריאה עכשיו"
    assert "בקריאה" in cards(at)[0]
