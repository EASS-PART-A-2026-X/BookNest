# Testing strategy for the book card page (?id=) and its quick windows (AppTest).
#   card:    every field | the days sum for a finished book | stars and review
#            | the button follows the status | "Start reading" sends a PATCH
#   missing: unknown id, not a number -> a friendly message, no traceback | server down
#   windows: "Edit rating and review" opens with the review and a plain Save
#            | "I started a new book" opens with its fields. (AppTest reruns the
#            whole page on a click inside a window, which closes it, so saving
#            from a window is covered by the forms.py tests and by e2e.)
#   Hebrew:  texts and dates in Hebrew
from pathlib import Path

from streamlit.testing.v1 import AppTest

from tests.conftest import book_json, refuse

APP = str(Path(__file__).parent.parent / "streamlit_app.py")


def open_card(book_id, language="English", **params):
    at = AppTest.from_file(APP, default_timeout=30)
    if language is not None:
        at.query_params["lang"] = language
    at.query_params["id"] = str(book_id)
    for name, value in params.items():
        at.query_params[name] = value
    at.run()
    at.switch_page("views/book.py").run()
    assert not at.exception, at.exception
    return at


def page_html(at):
    return " ".join(element.value for element in at.html)


def finished_book(language="en"):
    return book_json(
        7,
        "The Final Empire",
        genre="Fantasy",
        rating=4,
        review="A heist <with> magic.",
        started_at="2026-01-03",
        finished_at="2026-01-17",
        series_name="Mistborn",
        series_position=1,
        language=language,
    )


# "Edit the book" and "Change cover" stand on every card; the rest follow the status
EVERY_CARD = ("edit_all", "change_cover")


def actions(at):
    return [b for b in at.button if b.key not in EVERY_CARD]


def labels(at):
    return [b.label for b in actions(at)]


def test_card_shows_every_field_and_the_days(fake_backend):
    fake_backend.books = [finished_book()]

    at = open_card(7)

    html = page_html(at)
    assert at.title[0].value == "The Final Empire"
    for text in ("Fantasy", "Mistborn #1", "3 Jan 2026", "17 Jan 2026"):
        assert text in html
    assert "<b>14</b>" in html and "about 2.0 weeks" in html
    assert html.count('class="on"') == 4  # four gold stars
    assert "A heist &lt;with&gt; magic." in html
    assert labels(at) == ["Edit rating and review"]


def test_the_button_follows_the_status(fake_backend):
    fake_backend.books = [
        book_json(1, "Reading", status="reading", started_at="2026-11-01"),
        book_json(2, "Wanted", status="want_to_read"),
        book_json(3, "Not out", status="unreleased"),
    ]

    assert labels(open_card(1)) == ["I finished it!"]
    assert labels(open_card(2)) == ["Start reading"]
    assert labels(open_card(3)) == []


def test_start_reading_sends_status_and_today(fake_backend):
    fake_backend.books = [book_json(2, "Wanted", status="want_to_read")]
    at = open_card(2)

    actions(at)[0].click().run()

    [patch] = [r for r in fake_backend.requests if r.method == "PATCH"]
    assert patch.url.path == "/books/2"
    assert b'"status":"reading"' in patch.content.replace(b" ", b"")
    assert b'"started_at"' in patch.content


def test_unknown_book_is_friendly(fake_backend):
    fake_backend.books = [finished_book()]

    for wanted in ("99", "abc"):
        at = open_card(wanted)
        assert [i.title for i in at.info] == ["Book not found"]


def test_a_hebrew_book_opens_in_english_too(fake_backend):
    # one library: the card of a book written in Hebrew opens in English
    fake_backend.books = [finished_book(language="he")]

    at = open_card(7)  # the site in English

    assert not at.info
    assert at.button  # its edit button, as for any book


def test_card_with_the_server_down(fake_backend):
    fake_backend.fail = refuse

    at = open_card(7)

    assert at.error[0].title == "Can't reach the BookNest server"


def test_edit_window_opens_with_the_review(fake_backend):
    fake_backend.books = [finished_book()]
    at = open_card(7)

    actions(at)[0].click().run()

    assert at.text_area[0].value == "A heist <with> magic."
    assert "Save" in labels(at)  # editing: no celebration
    assert "Save and celebrate" not in labels(at)


def test_start_window_opens_with_its_fields(fake_backend):
    fake_backend.books = [book_json(1, "Reading", status="reading")]
    at = AppTest.from_file(APP, default_timeout=30)
    at.query_params["lang"] = "English"
    at.run()

    at.button(key="quick_start").click().run()

    assert [t.label for t in at.text_input] == ["Title", "Author", "Series"]
    assert at.selectbox(key="qs_genre").label == "Genre"  # chosen from the list


def test_back_to_my_story_opens_the_review_window_once(fake_backend):
    fake_backend.books = [book_json(1, "Reading", status="reading")]

    at = open_card(1, write="1")

    assert "Save and celebrate" in labels(at)  # the "I finished it" window
    assert at.text_area[0].label == "Review"
    assert "write" not in at.query_params  # a reload does not open it again


def test_review_window_is_not_opened_for_a_wanted_book(fake_backend):
    fake_backend.books = [book_json(1, "Later", status="want_to_read")]

    at = open_card(1, write="1")

    assert not at.text_area


def test_card_offers_the_whole_form_and_a_cover(fake_backend):
    fake_backend.books = [finished_book()]

    at = open_card(7)

    keys = {b.key: b.label for b in at.button}
    # the whole form, and under the cover: the cover picker, here on the card
    assert keys["edit_all"] == "Edit the book"
    assert keys["change_cover"] == "Add a cover"
    assert not [link for link in at.get("page_link") if link.proto.page == "edit_book"]


def test_a_book_with_a_cover_offers_to_change_it(fake_backend):
    book = finished_book() | {"cover_url": "https://example.com/c.jpg"}
    fake_backend.books = [book]

    at = open_card(7)

    assert [b.label for b in at.button if b.key == "change_cover"] == ["Change cover"]


def test_card_in_hebrew(fake_backend):
    fake_backend.books = [finished_book(language="he")]

    at = open_card(7, language=None)

    html = page_html(at)
    assert "03.01.2026" in html and "17.01.2026" in html
    assert "בערך 2.0 שבועות" in html
    assert labels(at) == ["עריכת דירוג וביקורת"]
