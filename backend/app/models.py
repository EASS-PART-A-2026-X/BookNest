from datetime import date, datetime

from sqlalchemy import String
from sqlmodel import Field, SQLModel


class Book(SQLModel, table=True):
    """How a book is stored. The rules live in app/schemas.py: a table model
    does not validate, so rows are always built from a validated BookCreate."""

    id: int | None = Field(default=None, primary_key=True)
    title: str
    author: str = Field(index=True)
    genre: str | None = None
    # plain text, so the column holds "reading", not the enum name "READING"
    status: str = Field(sa_type=String(20), index=True)
    rating: int | None = None
    review: str | None = None
    started_at: date | None = None
    finished_at: date | None = None
    series_name: str | None = Field(default=None, index=True)
    series_position: int | None = None
    # "en" or "he". server_default: rows from before this column existed are English
    language: str = Field(
        default="en",
        sa_type=String(2),
        index=True,
        sa_column_kwargs={"server_default": "en"},
    )
    cover_url: str | None = Field(default=None, sa_type=String(500))
    created_at: datetime
    updated_at: datetime
