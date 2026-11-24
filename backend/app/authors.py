"""The favorite-authors view: computed from books, never stored."""

from app.schemas import AuthorStats, BookPublic, BookStatus

FAVORITE_MIN_RATED = 2  # rated books; only finished books have a rating
FAVORITE_MIN_AVERAGE = 4.0


def is_favorite(rated_count: int, average_rating: float | None) -> bool:
    """The one place that decides who is a favorite author.

    At least 2 rated books, so one 5-star book alone is not enough.
    """
    return (
        rated_count >= FAVORITE_MIN_RATED
        and average_rating is not None
        and average_rating >= FAVORITE_MIN_AVERAGE
    )


def rank_authors(books: list[BookPublic]) -> list[AuthorStats]:
    """Authors with at least one finished book, most read first, then best rated."""
    finished = sorted(
        (book for book in books if book.status == BookStatus.FINISHED),
        key=lambda book: book.id,  # the first book added gives the shown name
    )
    groups: dict[str, list[BookPublic]] = {}
    for book in finished:  # one author per name, in any letter case
        groups.setdefault(book.author.lower(), []).append(book)

    authors = []
    for group in groups.values():
        ratings = [book.rating for book in group if book.rating is not None]
        average = sum(ratings) / len(ratings) if ratings else None
        authors.append(
            AuthorStats(
                rank=0,  # set below, once the list is sorted
                name=group[0].author,
                books_read=len(group),
                # rounded for display only; the rule sees the exact average
                average_rating=None if average is None else round(average, 1),
                rated_count=len(ratings),
                is_favorite=is_favorite(len(ratings), average),
            )
        )
    authors.sort(key=ranking_key)
    for rank, author in enumerate(authors, start=1):
        author.rank = rank
    return authors


def ranking_key(author: AuthorStats) -> tuple[int, bool, float, str]:
    """Most books first; then the higher average, no average last; then by name."""
    no_average = author.average_rating is None
    return (
        -author.books_read,
        no_average,
        -(author.average_rating or 0),
        author.name.lower(),
    )
