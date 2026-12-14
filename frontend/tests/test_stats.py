# Testing strategy for stats.py (pure functions, no Streamlit).
#   this year: finished this year counts | last year, or no finish date, does not
#   average:   only rated books | None when nothing is rated
#   active:    started with a next book counts | finished series, not started, no
#   series:    any letter case | position order, no position last
#   shelves:   each tab has its statuses; "want" includes unreleased; "all" all
#   order:     newest first | by title, any case | best rated first, unrated last
#   current:   the first started series with a next book | None
#   top lists: finished books only, most first, a tie keeps the first seen
#   days:      average of reading_days, books without them skipped | None
#   per year / ratings / statuses: counted, in a fixed order, zeros kept
#   shelf_of:  every status has a shelf
#   bookcase:  finished books only | authors alphabetical, any letter case is one
#              | series in position order, then books without a position
#              | unread positions become one gap per run, also before the first
#              | two editions at one position stand together | other books after
#              the series, oldest finish first, no date last | empty library
#   shelves:   a small case is one shelf | as few shelves as fit 7 each | at
#              most 3, as even as they can be | an author is never split
#              | pages of 7 places | a page cuts a series and shows both parts
#   period:    years newest first | one year or all finished | the pace year
#              | per month | five stars newest first | rated count
#   reading time: finished with both dates | reading (today minus start)
#              | finished without a start | not started
from datetime import date

from api import Book, SeriesSummary, Status
from stats import (
    AuthorShelf,
    Gap,
    SeriesRun,
    active_series,
    average_days,
    average_rating,
    bookcase,
    case_shelves,
    current_series,
    finished_by_author,
    finished_by_genre,
    finished_per_year,
    finished_years,
    five_stars,
    in_period,
    pace_year,
    per_month,
    rated,
    rating_counts,
    read_this_year,
    reading_now,
    reading_time,
    series_books,
    shelf_books,
    shelf_of,
    shelf_page,
    shelf_pages,
    sort_books,
    status_counts,
    top,
)
from tests.conftest import book_json, series_json

TODAY = date(2026, 11, 25)


def book(book_id, **fields):
    return Book.model_validate(book_json(book_id, **fields))


def series(name, read, known, **fields):
    return SeriesSummary.model_validate(series_json(name, read, known, **fields))


def test_read_this_year_counts_only_this_year():
    books = [
        book(1, finished_at="2026-01-17"),
        book(2, finished_at="2026-11-20"),
        book(3, finished_at="2025-12-31"),  # last year
        book(4, finished_at=None),  # finished, date unknown
        book(5, status="reading", started_at="2026-11-01"),
    ]

    assert read_this_year(books, TODAY) == 2


def test_reading_now():
    books = [book(1, status="reading"), book(2), book(3, status="want_to_read")]

    assert reading_now(books) == 1


def test_average_counts_only_rated_books():
    books = [book(1, rating=5), book(2, rating=3), book(3, rating=None)]

    assert average_rating(books) == 4.0


def test_average_is_none_when_nothing_is_rated():
    assert average_rating([book(1), book(2, status="reading")]) is None
    assert average_rating([]) is None


def test_active_series_are_started_and_have_a_next_book():
    next_book = book_json(9, status="want_to_read")
    all_series = [
        series("Started", 1, 3, next_to_read=next_book),  # counts
        series("Done", 2, 2),  # nothing next
        series("Not started", 0, 2, next_to_read=next_book),  # nothing read yet
    ]

    assert active_series(all_series) == 1


def test_series_books_any_letter_case_in_position_order():
    books = [
        book(1, title="Three", series_name="Mistborn", series_position=3),
        book(2, title="No number", series_name="MISTBORN"),
        book(3, title="One", series_name="mistborn", series_position=1),
        book(4, title="Other", series_name="Kingkiller", series_position=1),
    ]

    titles = [b.title for b in series_books(books, "Mistborn")]

    assert titles == ["One", "Three", "No number"]


# --- shelves and the home page ---


def test_each_shelf_holds_its_statuses():
    books = [
        book(1, status="finished"),
        book(2, status="reading"),
        book(3, status="want_to_read"),
        book(4, status="unreleased"),
    ]

    assert [b.id for b in shelf_books(books, "finished")] == [1]
    assert [b.id for b in shelf_books(books, "reading")] == [2]
    assert [b.id for b in shelf_books(books, "want")] == [3, 4]  # still ahead
    assert [b.id for b in shelf_books(books, "all")] == [1, 2, 3, 4]


def test_shelf_order_newest_first():
    books = [
        book(1, created_at="2026-01-01T10:00:00Z"),
        book(2, created_at="2026-03-01T10:00:00Z"),
        book(3, created_at="2026-02-01T10:00:00Z"),
    ]

    assert [b.id for b in sort_books(books, "added")] == [2, 3, 1]


def test_shelf_order_by_title_ignores_case():
    books = [book(1, title="b"), book(2, title="C"), book(3, title="A")]

    assert [b.id for b in sort_books(books, "title")] == [3, 1, 2]


def test_shelf_order_by_rating_puts_unrated_last():
    books = [
        book(1, title="Unrated"),
        book(2, title="Three", rating=3),
        book(3, title="Five", rating=5),
        book(4, title="Also five", rating=5),
    ]

    assert [b.id for b in sort_books(books, "rating")] == [4, 3, 2, 1]


def test_current_series_is_the_first_one_in_progress():
    next_book = book_json(9, "Next")
    all_series = [
        series("Not started", 0, 3, next_to_read=next_book),
        series("All read", 2, 2),
        series("Mistborn", 1, 3, next_to_read=next_book),
        series("Kingkiller", 1, 3, next_to_read=next_book),
    ]

    found = current_series(all_series)

    assert found is not None and found.name == "Mistborn"
    assert current_series(all_series[:2]) is None


# --- the Statistics page ---


def test_top_genre_counts_finished_books_most_first():
    books = [
        book(1, genre="Thriller"),
        book(2, genre="Fantasy"),
        book(3, genre="Fantasy"),
        book(4, genre="Romance", status="reading"),  # not finished
        book(5, genre="Romance", status="reading"),
        book(6, genre=None),  # no genre: not counted
    ]

    assert finished_by_genre(books, "en") == [("Fantasy", 2), ("Thriller and crime", 1)]
    assert top(finished_by_genre(books, "en")) == ("Fantasy", 2)


def test_genres_in_two_languages_are_one_genre():
    # free text from before the list, in both languages, and the list's code
    books = [
        book(1, genre="Fantasy"),
        book(2, genre="פנטזיה"),
        book(3, genre="fantasy"),
        book(4, genre="Cookbooks"),  # not on the list: kept as written
    ]

    assert finished_by_genre(books, "he") == [("פנטזיה", 3), ("Cookbooks", 1)]


def test_a_tie_keeps_the_first_author_seen():
    books = [book(1, author="Le Guin"), book(2, author="Rothfuss")]

    assert top(finished_by_author(books)) == ("Le Guin", 1)
    assert top([]) is None


def test_average_days_skips_books_without_dates():
    books = [
        book(1, reading_days=10),
        book(2, reading_days=15),
        book(3, reading_days=None),  # no start date
        book(4, status="reading", reading_days=99),  # not finished
    ]

    assert average_days(books) == 12  # 12.5 rounds to the even 12
    assert average_days([book(1)]) is None


def test_finished_per_year_oldest_first():
    books = [
        book(1, finished_at="2026-01-17"),
        book(2, finished_at="2025-03-20"),
        book(3, finished_at="2026-11-01"),
        book(4, finished_at=None),
    ]

    assert finished_per_year(books) == [("2025", 1), ("2026", 2)]


def test_rating_counts_from_five_down_with_zeros():
    books = [book(1, rating=5), book(2, rating=5), book(3, rating=3), book(4)]

    assert rating_counts(books) == [(5, 2), (4, 0), (3, 1), (2, 0), (1, 0)]


def test_status_counts_every_status_in_order():
    books = [book(1), book(2, status="reading"), book(3)]

    assert status_counts(books) == [
        (Status.READING, 1),
        (Status.FINISHED, 2),
        (Status.WANT_TO_READ, 0),
        (Status.UNRELEASED, 0),
    ]


def test_every_status_has_a_shelf():
    assert shelf_of(Status.FINISHED) == "finished"
    assert shelf_of(Status.READING) == "reading"
    assert shelf_of(Status.WANT_TO_READ) == "want"
    assert shelf_of(Status.UNRELEASED) == "want"


# --- the book card ---


def test_reading_time_of_a_finished_book():
    done = book(1, started_at="2026-01-03", finished_at="2026-01-17")

    spent = reading_time(done, TODAY)

    assert (spent.kind, spent.days) == ("done", 14)  # finish minus start
    assert spent.start == date(2026, 1, 3) and spent.end == date(2026, 1, 17)


def test_reading_time_so_far_counts_to_today():
    reading = book(1, status="reading", started_at="2026-11-20")

    spent = reading_time(reading, TODAY)

    assert (spent.kind, spent.days, spent.end) == ("so_far", 5, TODAY)


def test_reading_time_without_dates():
    assert reading_time(book(1, finished_at="2026-01-17"), TODAY).kind == "no_start"
    assert reading_time(book(1, status="want_to_read"), TODAY).kind == "not_yet"
    assert reading_time(book(1, status="reading"), TODAY).kind == "not_yet"


# --- the period and the reading story ---


def story_books():
    return [
        book(1, finished_at="2026-01-20", rating=5),
        book(2, finished_at="2026-01-05", rating=3),
        book(3, finished_at="2025-11-02", rating=5),
        book(4, finished_at=None),  # finished, date unknown
        book(5, status="reading"),
    ]


def test_finished_years_newest_first():
    assert finished_years(story_books()) == [2026, 2025]
    assert finished_years([book(1, status="reading")]) == []


def test_period_keeps_finished_books_of_that_year():
    assert [b.id for b in in_period(story_books(), 2026)] == [1, 2]
    assert [b.id for b in in_period(story_books(), None)] == [1, 2, 3, 4]


def test_pace_year_prefers_this_year_then_the_latest():
    books = story_books()

    assert pace_year(books, 2025, date(2026, 5, 1)) == 2025  # chosen
    assert pace_year(books, None, date(2026, 5, 1)) == 2026  # this year
    assert pace_year(books, None, date(2027, 5, 1)) == 2026  # latest with books
    assert pace_year([], None, date(2026, 5, 1)) is None


def test_per_month_counts_by_finish_month():
    months = per_month(story_books(), 2026)

    assert months[0] == 2 and sum(months) == 2
    assert per_month(story_books(), 2025)[10] == 1  # November


def test_five_stars_newest_first():
    assert [b.id for b in five_stars(story_books())] == [1, 3]


def test_rated_counts_finished_books_with_a_rating():
    assert rated(story_books()) == 3


def test_bookcase_holds_only_finished_books():
    books = [
        book(1, title="Read"),
        book(2, title="Reading", status="reading"),
        book(3, title="Want", status="want_to_read"),
        book(4, title="Not out", status="unreleased"),
    ]

    assert bookcase(books) == [AuthorShelf("Brandon Sanderson", [], [books[0]])]


def test_bookcase_authors_in_alphabetical_order_any_letter_case_is_one():
    rothfuss = book(1, author="Patrick Rothfuss")
    christie = book(2, author="Agatha Christie")
    christie_again = book(3, author=" agatha christie ")

    shelves = bookcase([rothfuss, christie, christie_again])

    assert [s.author for s in shelves] == ["Agatha Christie", "Patrick Rothfuss"]
    assert shelves[0].single == [christie, christie_again]


def test_bookcase_series_in_order_with_gaps_for_unread_books():
    two = book(1, series_name="Mistborn", series_position=2)
    five = book(2, series_name="Mistborn", series_position=5)
    six = book(3, series_name="mistborn", series_position=6)
    unnumbered = book(4, series_name="Mistborn")

    [shelf] = bookcase([unnumbered, six, five, two])

    assert shelf.series == [
        SeriesRun("Mistborn", [Gap(1, 1), two, Gap(3, 4), five, six, unnumbered])
    ]


def test_bookcase_two_editions_at_one_position_stand_together():
    english = book(1, series_name="Mistborn", series_position=1)
    hebrew = book(2, series_name="Mistborn", series_position=1, language="he")
    two = book(3, series_name="Mistborn", series_position=2)

    [shelf] = bookcase([two, hebrew, english])

    assert shelf.series[0].slots == [english, hebrew, two]


def test_bookcase_series_alphabetical_then_other_books_by_finish_date():
    stormlight = book(1, series_name="Stormlight", series_position=1)
    mistborn = book(2, series_name="Mistborn", series_position=1)
    no_date = book(3, title="Warbreaker")
    later = book(4, title="Elantris", finished_at="2026-03-01")
    earlier = book(5, title="Tress", finished_at="2025-05-01")

    [shelf] = bookcase([stormlight, no_date, later, mistborn, earlier])

    assert [run.name for run in shelf.series] == ["Mistborn", "Stormlight"]
    assert shelf.single == [earlier, later, no_date]


def test_bookcase_of_an_empty_library():
    assert bookcase([]) == []
    assert bookcase([book(1, status="reading")]) == []


def author(name, count, first_id=1):
    """An author's corner with `count` books outside any series."""
    books = [book(first_id + n, author=name) for n in range(count)]
    return AuthorShelf(name, [], books)


def sizes(shelves):
    return [[len(a.single) for a in shelf] for shelf in shelves]


def test_a_small_case_is_one_shelf():
    case = [author("A", 3), author("B", 4)]

    assert sizes(case_shelves(case)) == [[3, 4]]
    assert case_shelves([]) == []


def test_as_few_shelves_as_fit_seven_books_each():
    case = [author("A", 4), author("B", 4), author("C", 4)]

    # two shelves would need 8 on one; three fit with no arrows
    assert sizes(case_shelves(case)) == [[4], [4], [4]]


def test_at_most_three_shelves_as_even_as_they_can_be():
    case = [author(name, 5) for name in "ABCDEF"]

    assert sizes(case_shelves(case)) == [[5, 5], [5, 5], [5, 5]]


def test_one_big_author_stays_on_one_shelf():
    case = [author("A", 2), author("B", 12), author("C", 2)]

    shelves = case_shelves(case)

    assert sizes(shelves) == [[2], [12], [2]]
    assert [shelf_pages(shelf) for shelf in shelves] == [1, 2, 1]


def test_a_page_shows_seven_places_and_the_next_one_the_rest():
    shelf = [author("A", 5), author("B", 4, first_id=10)]

    first, second = shelf_page(shelf, 0), shelf_page(shelf, 1)

    assert [(a.author, len(a.single)) for a in first] == [("A", 5), ("B", 2)]
    assert [(a.author, len(a.single)) for a in second] == [("B", 2)]
    assert shelf_pages(shelf) == 2


def test_a_page_edge_cuts_a_series_and_names_it_on_both_pages():
    slots = [book(n, series_name="Saga", series_position=n) for n in range(1, 10)]
    shelf = [AuthorShelf("A", [SeriesRun("Saga", [Gap(10, 10), *slots])], [])]

    first, second = shelf_page(shelf, 0), shelf_page(shelf, 1)

    assert first[0].series[0].name == second[0].series[0].name == "Saga"
    assert first[0].series[0].slots == [Gap(10, 10), *slots[:6]]
    assert second[0].series[0].slots == slots[6:]
