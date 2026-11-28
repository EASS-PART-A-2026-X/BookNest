# Testing strategy for the Series and Statistics pages (AppTest, fake backend).
#   series: a card with progress, what's next and what's missing | its books in
#           order | a finished series says so | empty -> what to do | server down
#           | Hebrew
#   stats:  the four numbers | top genre and author, average days, the bar
#           charts (finished books only) | nothing finished -> "None yet"
#           | the authors table, a star only for a favorite
#           | no finished books -> what to do | server down | Hebrew
#   fresh:  after an edit, the series and statistics are read again
from pathlib import Path

from streamlit.testing.v1 import AppTest

import books_data
from tests.conftest import author_json, book_json, refuse, series_json

APP = str(Path(__file__).parent.parent / "streamlit_app.py")


def open_page(page, language="English"):
    at = AppTest.from_file(APP, default_timeout=30)
    if language is not None:
        at.query_params["lang"] = language
    at.run()
    at.switch_page(page).run()
    assert not at.exception, at.exception
    return at


def callouts(elements):
    return [(e.title, e.value) for e in elements]


def texts(at):
    """Every markdown and caption text on the page."""
    return [e.value for e in [*at.markdown, *at.caption]]


def mistborn(fake_backend, language="en", name="Mistborn"):
    next_book = book_json(2, "The Well of Ascension", status="want_to_read")
    fake_backend.books = [
        book_json(
            1,
            "The Final Empire",
            series_name=name,
            series_position=1,
            rating=5,
            language=language,
        ),
        book_json(
            2,
            "The Well of Ascension",
            series_name=name,
            series_position=2,
            status="want_to_read",
            language=language,
        ),
        book_json(
            3,
            "Hero of Ages",
            series_name=name,
            series_position=4,
            status="unreleased",
            language=language,
        ),
    ]
    fake_backend.series = [
        series_json(
            name,
            1,
            3,
            next_to_read=next_book,
            missing_count=1,
            upcoming_count=1,
            missing_positions=[3],
            language=language,
        )
    ]


# --- series ---


def test_series_card_shows_progress_next_and_missing(fake_backend):
    mistborn(fake_backend)

    at = open_page("views/series.py")

    assert at.subheader[0].value == "Mistborn"
    assert "1 of 3 read" in str(at.get("progress")[0].proto.text)
    [stack] = [e.value for e in at.html if 'class="covers"' in e.value]
    assert stack.index("The Final Empire") < stack.index("The Well of Ascension")
    shown = texts(at)
    assert "Next up: **The Well of Ascension**" in shown
    assert "Not in your library yet: book 3 · Not out yet: 1" in shown


def test_series_books_are_in_order(fake_backend):
    mistborn(fake_backend)

    at = open_page("views/series.py")

    lines = [e.value for e in at.expander[0].markdown]
    # "1\." keeps it a plain line: a Markdown numbered list puts the number far
    # from the title in Hebrew
    assert lines == [
        "1\\. The Final Empire · Finished ★★★★★",
        "2\\. The Well of Ascension · Want to read",
        "4\\. Hero of Ages · Unreleased",
    ]


def test_finished_series_says_so(fake_backend):
    fake_backend.series = [series_json("Elantris", 1, 1)]

    at = open_page("views/series.py")

    assert "Every book read" in texts(at)


def test_no_series_says_what_to_do(fake_backend):
    at = open_page("views/series.py")

    [(title, body)] = callouts(at.info)
    assert title == "No series yet"
    assert "give it a series" in body


def test_series_page_server_down(fake_backend):
    fake_backend.fail = refuse

    at = open_page("views/series.py")

    [(title, _)] = callouts(at.error)
    assert title == "Can't reach the BookNest server"


def test_series_page_in_hebrew(fake_backend):
    mistborn(fake_backend, language="he", name="הערפילאים")

    at = open_page("views/series.py", language=None)

    assert at.title[0].value == "הסדרות שלי"
    assert at.subheader[0].value == "הערפילאים"
    assert "נקראו 1 מתוך 3" in str(at.get("progress")[0].proto.text)


# --- statistics ---


def library(fake_backend):
    mistborn(fake_backend)
    fake_backend.books += [
        book_json(
            4,
            "The Name of the Wind",
            author="Patrick Rothfuss",
            rating=3,
            finished_at="2026-03-01",
        ),
        book_json(5, "Elantris", status="reading"),
    ]
    fake_backend.books[0]["finished_at"] = "2025-06-01"  # last year
    fake_backend.authors = [
        author_json(
            1,
            "Brandon Sanderson",
            books_read=2,
            average_rating=4.5,
            rated_count=2,
            is_favorite=True,
        ),
        author_json(2, "Patrick Rothfuss", average_rating=3.0, rated_count=1),
    ]


def metrics(at):
    return {m.label: m.value for m in at.metric}


def test_statistics_favourites_and_charts(fake_backend):
    fake_backend.books = [
        book_json(1, "A", genre="Fantasy", finished_at="2026-01-20", reading_days=10),
        book_json(2, "B", genre="Fantasy", finished_at="2025-05-01", reading_days=20),
        book_json(3, "C", genre="Thriller", author="Lee Child", rating=4),
        book_json(4, "D", genre="Romance", status="reading"),  # not finished
    ]

    at = open_page("views/statistics.py")

    shown = metrics(at)
    assert shown["Genre I read most"] == "Fantasy"  # 2 finished, the romance isn't
    assert shown["Author I read most"] == "Brandon Sanderson"
    assert shown["Average time to finish"] == "15 days"  # (10 + 20) / 2
    assert shown["Books in the library"] == "4"
    charts = " ".join(element.value for element in at.html)
    assert "<span>Fantasy</span>" in charts and "<span>Romance</span>" not in charts
    assert "<span>2025</span>" in charts and "<span>2026</span>" in charts
    assert "Top genre: Fantasy (2 books). Top author: Brandon Sanderson (2 books)." in (
        charts
    )


def story(fake_backend):
    fake_backend.books = [
        book_json(1, "A", genre="Fantasy", rating=5, finished_at="2026-01-20"),
        book_json(2, "B", genre="Thriller", rating=5, finished_at="2025-11-02"),
        book_json(
            3,
            "C",
            genre="Thriller",
            author="Lee Child",
            rating=3,
            finished_at="2025-04-01",
        ),
        book_json(4, "D", status="reading"),
    ]


def html_of(at):
    return " ".join(element.value for element in at.html)


def test_reading_story_shows_shares_months_and_five_stars(fake_backend):
    story(fake_backend)

    at = open_page("views/statistics.py")

    page = html_of(at)
    assert at.selectbox(key="period").options == ["All years", "2026", "2025"]
    assert "<small>67%</small>" in page  # Thriller: 2 of 3 finished books
    assert page.count('class="mcol"') == 12
    [stack] = [e.value for e in at.html if 'class="covers"' in e.value]
    assert stack.index(">A<") < stack.index(">B<")  # newest five-star first
    assert "3 of 3 books are rated. 0 still wait for yours." in texts(at)


def test_period_filter_narrows_the_story_to_one_year(fake_backend):
    story(fake_backend)
    at = open_page("views/statistics.py")

    at.selectbox(key="period").set_value(2025).run()

    page = html_of(at)
    assert "Top genre: Thriller and crime (2 books)" in page
    assert "Your reading pace in 2025" in page
    [stack] = [e.value for e in at.html if 'class="covers"' in e.value]
    assert ">B<" in stack and ">A<" not in stack


def test_statistics_with_nothing_finished_says_none_yet(fake_backend):
    fake_backend.books = [book_json(1, "A", status="reading")]

    at = open_page("views/statistics.py")

    shown = metrics(at)
    assert shown["Genre I read most"] == "None yet"
    assert shown["Average time to finish"] == "—"
    assert 'class="insight"' not in " ".join(e.value for e in at.html)


def test_statistics_numbers(fake_backend):
    library(fake_backend)

    at = open_page("views/statistics.py")

    shown = metrics(at)
    assert {label: shown[label] for label in list(shown)[:4]} == {
        "Read this year": "1",  # the 2025 book does not count
        "Reading now": "1",
        "Average rating": "4.0 ★",  # (5 + 3) / 2: unrated books do not count
        "Series in progress": "1",
    }


def test_only_a_favorite_author_gets_a_star(fake_backend):
    library(fake_backend)

    at = open_page("views/statistics.py")

    table = at.dataframe[0].value
    assert list(table["Author"]) == ["Brandon Sanderson", "Patrick Rothfuss"]
    assert list(table["Favorite"]) == ["★", ""]
    assert list(table["Average"]) == ["★★★★☆", "★★★☆☆"]


def test_no_finished_books_says_what_to_do(fake_backend):
    fake_backend.books = [book_json(1, status="reading")]

    at = open_page("views/statistics.py")

    [(title, _)] = callouts(at.info)
    assert title == "No finished books yet"
    assert metrics(at)["Average rating"] == "—"


def test_statistics_page_server_down(fake_backend):
    fake_backend.fail = refuse

    at = open_page("views/statistics.py")

    [(title, _)] = callouts(at.error)
    assert title == "Can't reach the BookNest server"
    assert not at.metric


def test_statistics_page_in_hebrew(fake_backend):
    library(fake_backend)
    for item in [*fake_backend.books, *fake_backend.series, *fake_backend.authors]:
        item["language"] = "he"

    at = open_page("views/statistics.py", language=None)

    assert at.title[0].value == "סיפור הקריאה שלי"
    assert metrics(at)["בקריאה עכשיו"] == "1"
    assert "אהוב" in at.dataframe[0].value.columns


# --- fresh ---


def test_series_are_read_again_after_a_change(fake_backend):
    fake_backend.series = [series_json("Mistborn", 1, 3)]
    at = open_page("views/series.py")
    assert "1 of 3 read" in str(at.get("progress")[0].proto.text)

    fake_backend.series = [series_json("Mistborn", 2, 3)]
    books_data.books_changed()  # what every add, edit and delete calls
    at.run()

    assert "2 of 3 read" in str(at.get("progress")[0].proto.text)
