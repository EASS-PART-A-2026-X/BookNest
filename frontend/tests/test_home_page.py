# Testing strategy for the home page (AppTest).
#   numbers: read this year (and in all), reading now, average, active series
#   hero:    the illustration | "Back to my book" opens the book I'm reading
#            now, with its review window | reading nothing -> start a new book
#   bookcase: only finished books, by author | each links to its book card
#            | a series book shows its number
#            | nothing finished -> the first shelf invites
#            | a long shelf turns with arrows: next, then back, with "2 / 2"
#            | always 3 shelves: the first empty one invites to add a book,
#            a full case has no invitation
#   side:    "Reading now" shows the books being read, and always offers to
#            start one | "Want to read" includes unreleased, newest first, with
#            the count | each small cover links to its card | empty -> says so
#   states:  empty library -> next step | server down | Hebrew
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


def shelf(at):
    """The books standing on the bookcase, in order."""
    return [e.value for e in at.html if 'class="sbook"' in e.value]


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

    assert hero_link(at) == [("Back to my book", "book", "id=3&write=1")]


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


# --- the bookcase ---


def test_bookcase_holds_only_finished_books(fake_backend):
    demo(fake_backend)

    at = open_home()

    shown = shelf(at)
    assert len(shown) == 2
    assert "Elantris" in shown[0] and "The Final Empire" in shown[1]  # no series first
    assert "Books on the shelves" not in str([c.value for c in at.caption])


def test_each_book_on_the_shelf_links_to_its_card(fake_backend):
    demo(fake_backend)

    at = open_home()

    links = [
        (link.proto.page, link.proto.query_string)
        for link in at.get("page_link")
        if link.label == "Open the book card"
    ]
    assert sorted(links) == [("book", "id=1"), ("book", "id=2")]


def test_a_series_book_shows_its_number_and_series(fake_backend):
    demo(fake_backend)
    fake_backend.books[0] |= {"series_name": "Mistborn", "series_position": 1}

    at = open_home()

    html = "".join(e.value for e in at.html)
    assert '<div class="sline">Mistborn</div>' in html
    assert '<span class="num">1</span>' in html


def test_nothing_finished_says_the_shelves_wait(fake_backend):
    fake_backend.books = [book_json(1, "Warbreaker", status="reading")]

    at = open_home()

    assert not shelf(at)
    assert len(invitations(at)) == 1  # the first, empty shelf invites a book


def test_a_long_shelf_turns_with_arrows(fake_backend):
    fake_backend.books = [book_json(n, f"Book {n:02}") for n in range(1, 11)]

    at = open_home()

    assert len(shelf(at)) == 7
    assert "case_prev_0" not in [b.key for b in at.button]  # nothing back yet
    at.button(key="case_next_0").click().run()

    shown = shelf(at)
    assert len(shown) == 3 and "Book 08" in shown[0]
    assert '<span class="cturn">2 / 2</span>' in [e.value for e in at.html]
    at.button(key="case_prev_0").click().run()
    assert len(shelf(at)) == 7


def invitations(at):
    return [e.value for e in at.html if 'class="sinvite"' in e.value]


def test_the_first_empty_shelf_invites_to_add_a_book(fake_backend):
    demo(fake_backend)

    at = open_home()

    [invite] = invitations(at)
    assert "This shelf is waiting for your next books" in invite
    assert "add_book" in [link.proto.page for link in at.get("page_link")]


def test_a_full_case_has_no_invitation(fake_backend):
    fake_backend.books = [book_json(n, author=f"Author {n // 7}") for n in range(21)]

    at = open_home()

    assert not invitations(at)
    assert len(shelf(at)) == 21


# --- reading now and want to read ---


def side_links(at):
    """The small covers' links: their label is the book's title."""
    return [
        (link.label, link.proto.query_string)
        for link in at.get("page_link")
        if link.proto.page == "book"
        and link.label not in ("Open the book card", "Back to my book")
    ]


def test_side_cards_show_reading_and_want_to_read(fake_backend):
    demo(fake_backend)

    at = open_home()

    # unreleased counts as still ahead; newest first (same time: by id)
    assert side_links(at) == [
        ("The Well of Ascension", "id=3"),
        ("The Doors of Stone", "id=5"),
        ("The Hero of Ages", "id=4"),
    ]
    assert "**Want to read · 2**" in [m.value for m in at.markdown]


def test_reading_card_always_offers_to_start_a_book(fake_backend):
    demo(fake_backend)

    at = open_home()

    assert at.button(key="quick_start").label == "I started a new book"


def test_empty_side_cards_say_so(fake_backend):
    fake_backend.books = [book_json(1, "Done")]

    at = open_home()

    captions = [c.value for c in at.caption]
    assert "Nothing being read" in captions and "The list is empty" in captions
    assert not side_links(at)


# --- states ---


def test_empty_home_points_to_adding_a_book(fake_backend):
    at = open_home()

    assert at.info[0].value.startswith("The shelf is still empty")
    assert not shelf(at)


def test_home_with_the_server_down_says_what_to_do(fake_backend):
    fake_backend.fail = refuse

    at = open_home()

    [(title, _)] = callouts(at.error)
    assert title == "Can't reach the BookNest server"
    assert not shelf(at)


def test_home_in_hebrew(fake_backend):
    demo(fake_backend, language="he")

    at = open_home(language=None)

    assert at.title[0].value == "הספרייה שלי"
    assert len(shelf(at)) == 2
    assert "**רוצה לקרוא · 2**" in [m.value for m in at.markdown]
    assert hero_link(at)[0][0] == "חזרה לספר שלי"
    assert 'class="hero flip"' not in "".join(e.value for e in at.html)
