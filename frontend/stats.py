"""The numbers on the home, Statistics and Series pages. No Streamlit, no HTTP."""

from collections import Counter
from dataclasses import dataclass
from datetime import date

from api import Book, SeriesSummary, Status
from genres import genre_label
from i18n import Lang


def read_this_year(books: list[Book], today: date) -> int:
    """Books finished in this calendar year."""
    return sum(
        1
        for book in books
        if book.status == Status.FINISHED
        and book.finished_at is not None
        and book.finished_at.year == today.year
    )


def reading_now(books: list[Book]) -> int:
    return sum(1 for book in books if book.status == Status.READING)


def average_rating(books: list[Book]) -> float | None:
    """The average of the books that have a rating; None when none has one."""
    ratings = [book.rating for book in books if book.rating is not None]
    if not ratings:
        return None
    return sum(ratings) / len(ratings)


def active_series(series: list[SeriesSummary]) -> int:
    """Series I started (read at least one book) that still have a next book."""
    return sum(1 for s in series if s.read_count > 0 and s.next_to_read is not None)


def series_books(books: list[Book], name: str) -> list[Book]:
    """The books of one series (any letter case), in position order; books
    without a position last, in the order they were added."""
    in_series = [
        book
        for book in books
        if book.series_name is not None and book.series_name.lower() == name.lower()
    ]
    return sorted(
        in_series,
        key=lambda book: (book.series_position is None, book.series_position or 0),
    )


# --- the shelf on the home page: status tabs and order ---

SHELVES: dict[str, tuple[Status, ...]] = {
    "all": tuple(Status),
    "reading": (Status.READING,),
    "finished": (Status.FINISHED,),
    # what is still ahead, including books that are not out yet
    "want": (Status.WANT_TO_READ, Status.UNRELEASED),
}
ORDERS = ("added", "title", "rating")


def shelf_books(books: list[Book], shelf: str) -> list[Book]:
    """The books under one status tab (a key of SHELVES)."""
    return [book for book in books if book.status in SHELVES[shelf]]


def sort_books(books: list[Book], order: str) -> list[Book]:
    """The shelf in one of ORDERS: newest first, by title, or best rated first
    (unrated books last; ties by title)."""
    if order == "title":
        return sorted(books, key=lambda book: book.title.casefold())
    if order == "rating":
        return sorted(
            books, key=lambda book: (-(book.rating or 0), book.title.casefold())
        )
    return sorted(books, key=lambda book: (book.created_at, book.id), reverse=True)


def finished_total(books: list[Book]) -> int:
    """How many books I have finished, in all years."""
    return sum(1 for b in books if b.status == Status.FINISHED)


def current_book(books: list[Book]) -> Book | None:
    """The book I'm reading now: the latest started one (a start date beats
    none), then the latest changed. None when nothing is being read."""
    reading = [b for b in books if b.status == Status.READING]
    return max(
        reading,
        key=lambda b: (b.started_at or date.min, b.updated_at),
        default=None,
    )


def current_series(series: list[SeriesSummary]) -> SeriesSummary | None:
    """The first series I'm in the middle of: one book read and a next one."""
    return next((s for s in series if s.read_count > 0 and s.next_to_read), None)


# --- the bookcase on the home page: finished books, by author and series ---


@dataclass(frozen=True)
class Gap:
    """Series books not read yet, between read ones: one empty place on the
    shelf for the run of positions first..last (first == last for one book)."""

    first: int
    last: int


@dataclass(frozen=True)
class SeriesRun:
    """One series on the shelf: its read books in order, with gaps where a
    book was not read yet. Books without a position stand at the end."""

    name: str
    slots: list[Book | Gap]


@dataclass(frozen=True)
class AuthorShelf:
    """One author's corner of the bookcase: their series, then the books
    outside any series, oldest finish first (no finish date last)."""

    author: str
    series: list[SeriesRun]
    single: list[Book]


def _key(text: str) -> str:
    """Names match in any letter case and with spaces around them."""
    return text.strip().casefold()


def _series_run(name: str, books: list[Book]) -> SeriesRun:
    placed = sorted(
        (b.series_position, b.id, b) for b in books if b.series_position is not None
    )
    slots: list[Book | Gap] = []
    expected = 1  # the next position the shelf is waiting for
    for position, _, book in placed:
        if position > expected:
            slots.append(Gap(expected, position - 1))
        slots.append(book)
        expected = max(expected, position + 1)
    unnumbered = [b for b in books if b.series_position is None]
    unnumbered.sort(key=lambda b: b.id)
    slots += unnumbered
    return SeriesRun(name, slots)


def bookcase(books: list[Book]) -> list[AuthorShelf]:
    """The finished books, arranged for the shelves: authors in alphabetical
    order, each with their series (alphabetical) and then their other books.
    An author or series written in two letter cases is one, shown as first
    seen."""
    authors: dict[str, list[Book]] = {}
    for book in _finished(books):
        authors.setdefault(_key(book.author), []).append(book)

    shelves = []
    for key in sorted(authors):
        own = authors[key]
        series: dict[str, list[Book]] = {}
        for book in own:
            if book.series_name:
                series.setdefault(_key(book.series_name), []).append(book)
        runs = [
            _series_run((series[name][0].series_name or "").strip(), series[name])
            for name in sorted(series)
        ]
        single = sorted(
            (b for b in own if not b.series_name),
            key=lambda b: (b.finished_at is None, b.finished_at or date.min, b.id),
        )
        shelves.append(AuthorShelf(own[0].author.strip(), runs, single))
    return shelves


# A shelf shows this many places (books and empty places) at once; a longer
# shelf turns with arrows. The bookcase has this many shelves at most, so a big
# library does not make a long page
SHELF_PLACES = 7
CASE_SHELVES = 3


def places(author: AuthorShelf) -> int:
    """How many places an author takes on a shelf: books and empty places."""
    return sum(len(run.slots) for run in author.series) + len(author.single)


def _balanced(sizes: list[int], parts: int) -> list[int]:
    """Where to cut `sizes` into `parts` runs in a row, so the biggest run is
    as small as it can be: the index each run after the first starts at."""
    n = len(sizes)
    total = [0]
    for size in sizes:
        total.append(total[-1] + size)
    # best[k][j]: the biggest run when the first j sizes make k runs
    best = [[float("inf")] * (n + 1) for _ in range(parts + 1)]
    cut = [[0] * (n + 1) for _ in range(parts + 1)]
    best[0][0] = 0
    for k in range(1, parts + 1):
        for j in range(k, n + 1):
            for i in range(k - 1, j):
                biggest = max(best[k - 1][i], total[j] - total[i])
                if biggest < best[k][j]:
                    best[k][j], cut[k][j] = biggest, i
    starts, j = [], n
    for k in range(parts, 1, -1):
        j = cut[k][j]
        starts.append(j)
    return starts[::-1]


def case_shelves(case: list[AuthorShelf]) -> list[list[AuthorShelf]]:
    """The authors on the shelves, in their order, never one author on two
    shelves: as few shelves as can hold everyone without arrows, up to
    CASE_SHELVES; past that the shelves are as even as they can be."""
    sizes = [places(author) for author in case]
    shelves: list[list[AuthorShelf]] = []
    for parts in range(1, min(CASE_SHELVES, len(case)) + 1):
        edges = [0, *_balanced(sizes, parts), len(case)]
        shelves = [case[a:b] for a, b in zip(edges, edges[1:], strict=False)]
        if max(sum(places(a) for a in shelf) for shelf in shelves) <= SHELF_PLACES:
            break
    return shelves


def shelf_pages(shelf: list[AuthorShelf]) -> int:
    """How many turns of the arrows one shelf has: 1 for a shelf that fits."""
    return max(1, -(-sum(places(author) for author in shelf) // SHELF_PLACES))


def shelf_page(shelf: list[AuthorShelf], page: int) -> list[AuthorShelf]:
    """The part of one shelf seen at once: places page*SHELF_PLACES onward, at
    most SHELF_PLACES. An author or series cut by the edge shows on both turns,
    each with its own name plate or series line."""
    start, end = page * SHELF_PLACES, (page + 1) * SHELF_PLACES
    seen, before = [], 0  # before: places of the shelf before this author/run

    def cut[T](items: list[T]) -> list[T]:
        return items[max(0, start - before) : max(0, end - before)]

    for author in shelf:
        runs = []
        for run in author.series:
            if slots := cut(run.slots):
                runs.append(SeriesRun(run.name, slots))
            before += len(run.slots)
        single = cut(author.single)
        before += len(author.single)
        if runs or single:
            seen.append(AuthorShelf(author.author, runs, single))
    return seen


# --- the Statistics page ---


def _finished(books: list[Book]) -> list[Book]:
    return [book for book in books if book.status == Status.FINISHED]


def _most_first(counts: Counter[str]) -> list[tuple[str, int]]:
    """Largest count first; a tie keeps the order in which they first appeared."""
    return counts.most_common()


def finished_by_genre(books: list[Book], lang: Lang) -> list[tuple[str, int]]:
    """Finished books per genre, in the site's language: "Fantasy" and
    "פנטזיה" saved before the list are one genre."""
    labels = (genre_label(b.genre, lang) for b in _finished(books))
    return _most_first(Counter(label for label in labels if label))


def finished_by_author(books: list[Book]) -> list[tuple[str, int]]:
    return _most_first(Counter(b.author for b in _finished(books)))


def top(rows: list[tuple[str, int]]) -> tuple[str, int] | None:
    """The first row of a most-first list, or None when it is empty."""
    return rows[0] if rows else None


def average_days(books: list[Book]) -> int | None:
    """How many days a finished book took on average (from its start and finish
    dates, which the backend turns into reading_days). None when no book has both."""
    days = [b.reading_days for b in _finished(books) if b.reading_days is not None]
    if not days:
        return None
    return round(sum(days) / len(days))


def finished_per_year(books: list[Book]) -> list[tuple[str, int]]:
    """Finished books per year of their finish date, oldest year first."""
    years = Counter(
        str(b.finished_at.year) for b in _finished(books) if b.finished_at is not None
    )
    return sorted(years.items())


def rating_counts(books: list[Book]) -> list[tuple[int, int]]:
    """How many finished books got each rating, from 5 stars down to 1."""
    ratings = Counter(b.rating for b in _finished(books) if b.rating is not None)
    return [(stars, ratings[stars]) for stars in range(5, 0, -1)]


# --- the period filter and the reading story (Codex's statistics) ---


def finished_years(books: list[Book]) -> list[int]:
    """The years in which a book was finished, newest first."""
    return sorted(
        {b.finished_at.year for b in _finished(books) if b.finished_at}, reverse=True
    )


def in_period(books: list[Book], year: int | None) -> list[Book]:
    """The finished books of one year (by finish date), or all of them for None.
    Books in other states are left out: the story is about finished books."""
    finished = _finished(books)
    if year is None:
        return finished
    return [b for b in finished if b.finished_at and b.finished_at.year == year]


def pace_year(books: list[Book], year: int | None, today: date) -> int | None:
    """The year the monthly chart shows: the chosen one; for all years, this
    year if a book was finished in it, else the latest year; None without any."""
    if year is not None:
        return year
    years = finished_years(books)
    if not years:
        return None
    return today.year if today.year in years else years[0]


def per_month(books: list[Book], year: int) -> list[int]:
    """How many books were finished in each month of `year`, January first."""
    months = Counter(
        b.finished_at.month
        for b in _finished(books)
        if b.finished_at and b.finished_at.year == year
    )
    return [months[month] for month in range(1, 13)]


def five_stars(books: list[Book]) -> list[Book]:
    """The finished books rated 5, newest finish first (no date last)."""
    best = [b for b in _finished(books) if b.rating == 5]
    return sorted(best, key=lambda b: b.finished_at or date.min, reverse=True)


def rated(books: list[Book]) -> int:
    """How many finished books have a rating."""
    return sum(1 for b in _finished(books) if b.rating is not None)


def status_counts(books: list[Book]) -> list[tuple[Status, int]]:
    """How many books have each status, in the order of the status buttons."""
    counts = Counter(book.status for book in books)
    return [(status, counts[status]) for status in Status]


def shelf_of(status: Status) -> str:
    """The shelf (a key of SHELVES) a book with this status stands on."""
    return next(
        shelf
        for shelf, statuses in SHELVES.items()
        if shelf != "all" and status in statuses
    )


# --- the book card ---


@dataclass(frozen=True)
class ReadingTime:
    """How long a book took, for the "How long it took me" box.

    kind: "done" (finished, both dates) | "so_far" (reading: today minus the
    start) | "no_start" (finished, a date missing) | "not_yet" (not started)."""

    kind: str
    start: date | None = None
    end: date | None = None
    days: int | None = None


def reading_time(book: Book, today: date) -> ReadingTime:
    if book.status == Status.FINISHED:
        if book.started_at is None or book.finished_at is None:
            return ReadingTime("no_start")
        days = (book.finished_at - book.started_at).days
        return ReadingTime("done", book.started_at, book.finished_at, days)
    if book.status == Status.READING and book.started_at is not None:
        return ReadingTime(
            "so_far", book.started_at, today, (today - book.started_at).days
        )
    return ReadingTime("not_yet")
