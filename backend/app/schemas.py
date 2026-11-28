from datetime import date, datetime
from enum import StrEnum
from typing import Annotated, Self

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    computed_field,
    field_validator,
    model_validator,
)

# Text is trimmed first, then must hold 1..max_length characters
Title = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)
]
Author = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)
]
Genre = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)
]
Review = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=5000)
]
SeriesName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)
]
# A link to a cover image: http(s), no spaces, at most 500 characters
CoverUrl = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, min_length=1, max_length=500, pattern=r"^https?://\S+$"
    ),
]
# strict: reject "5", 5.5 and True instead of quietly converting them
Rating = Annotated[int, Field(ge=1, le=5, strict=True)]
SeriesPosition = Annotated[int, Field(ge=1, le=100, strict=True)]


class BookStatus(StrEnum):
    READING = "reading"
    FINISHED = "finished"
    WANT_TO_READ = "want_to_read"
    UNRELEASED = "unreleased"


class BookLanguage(StrEnum):
    """The language a book is listed in; the site shows one language at a time."""

    EN = "en"
    HE = "he"


class BookCreate(BaseModel):
    """A complete, valid book. Also used to re-check a book after a PATCH merge."""

    model_config = ConfigDict(extra="forbid")

    title: Title
    author: Author
    genre: Genre | None = None
    status: BookStatus = BookStatus.FINISHED
    rating: Rating | None = None
    review: Review | None = None
    started_at: date | None = None
    finished_at: date | None = None
    series_name: SeriesName | None = None
    series_position: SeriesPosition | None = None
    language: BookLanguage = BookLanguage.EN
    # Found in Open Library when a book is added, or pasted by the user
    cover_url: CoverUrl | None = None

    @field_validator("started_at", "finished_at")
    @classmethod
    def not_in_future(cls, value: date | None) -> date | None:
        if value is not None and value > date.today():
            raise ValueError("must not be in the future")
        return value

    @model_validator(mode="after")
    def check_rules(self) -> Self:
        if self.status != BookStatus.FINISHED:
            for name in ("rating", "review", "finished_at"):
                if getattr(self, name) is not None:
                    raise ValueError(f"{name} is allowed only for finished books")
        if self.status not in (BookStatus.READING, BookStatus.FINISHED):
            if self.started_at is not None:
                raise ValueError(
                    "started_at is allowed only for reading or finished books"
                )
        if self.started_at and self.finished_at and self.finished_at < self.started_at:
            raise ValueError("finished_at must not be before started_at")
        if self.series_position is not None and self.series_name is None:
            raise ValueError("series_position requires series_name")
        return self


class BookUpdate(BaseModel):
    """A partial change. Cross-field rules run later, on the merged book."""

    model_config = ConfigDict(extra="forbid")

    title: Title | None = None
    author: Author | None = None
    genre: Genre | None = None
    status: BookStatus | None = None
    rating: Rating | None = None
    review: Review | None = None
    started_at: date | None = None
    finished_at: date | None = None
    series_name: SeriesName | None = None
    series_position: SeriesPosition | None = None
    language: BookLanguage | None = None
    cover_url: CoverUrl | None = None

    @field_validator("title", "author", "status", "language")
    @classmethod
    def not_null(cls, value: object) -> object:
        # runs only when the field is sent, so an explicit null is rejected
        if value is None:
            raise ValueError("cannot be null")
        return value


class BookPublic(BookCreate):
    id: int
    created_at: datetime
    updated_at: datetime

    @computed_field  # type: ignore[prop-decorator]  # pydantic's documented pattern
    @property
    def reading_days(self) -> int | None:
        """Days spent reading, counting both ends: same day = 1."""
        if self.started_at is None or self.finished_at is None:
            return None
        return (self.finished_at - self.started_at).days + 1


class SeriesSummary(BaseModel):
    """Progress in one series, derived from the books in the library."""

    name: str
    read_count: int  # finished books
    known_count: int  # every book of the series in the library
    next_to_read: BookPublic | None  # the book being read, else the first unread
    missing_count: int  # want_to_read books
    upcoming_count: int  # unreleased books
    missing_positions: list[int]  # gaps below the highest known position


class SeriesDetail(SeriesSummary):
    books: list[BookPublic]  # in position order; books without a position last
    missing: list[BookPublic]
    upcoming: list[BookPublic]


class AuthorStats(BaseModel):
    """How much I read and liked one author, derived from the library."""

    rank: int  # 1 = the author I read most, then rated highest
    name: str
    books_read: int  # finished books
    average_rating: float | None  # rated finished books only; None if none rated
    rated_count: int  # how many ratings the average is based on
    is_favorite: bool


class CoverSearch(BaseModel):
    """What POST /books/find-covers did: how many books had no cover, and for
    how many of them one was found and saved."""

    checked: int
    found: int


class CoverChoice(BaseModel):
    """One cover GET /covers found: the image, and the book it belongs to, so
    the user can tell a right cover from a wrong one."""

    url: str
    title: str
    author: str
    source: str
