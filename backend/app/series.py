"""The series view: computed from books, never stored."""

from app.schemas import BookPublic, BookStatus, SeriesDetail


def in_series_order(book: BookPublic) -> tuple[bool, int, int]:
    # books with a position first, by position; the rest after, by id
    return (book.series_position is None, book.series_position or 0, book.id)


def build_series(books: list[BookPublic]) -> SeriesDetail:
    """Progress in one series. `books` share a series name, in any letter case."""
    ordered = sorted(books, key=in_series_order)

    def with_status(status: BookStatus) -> list[BookPublic]:
        return [book for book in ordered if book.status == status]

    reading = with_status(BookStatus.READING)
    missing = with_status(BookStatus.WANT_TO_READ)
    upcoming = with_status(BookStatus.UNRELEASED)
    # An unreleased book can never be next: it cannot be read yet
    candidates = reading + missing
    next_to_read = candidates[0] if candidates else None
    known = {b.series_position for b in ordered if b.series_position is not None}
    gaps = [p for p in range(1, max(known, default=0)) if p not in known]
    return SeriesDetail(
        name=ordered[0].series_name or "",
        read_count=len(with_status(BookStatus.FINISHED)),
        known_count=len(ordered),
        next_to_read=next_to_read,
        missing_count=len(missing),
        upcoming_count=len(upcoming),
        missing_positions=gaps,
        books=ordered,
        missing=missing,
        upcoming=upcoming,
    )
