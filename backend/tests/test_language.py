# Testing strategy for a book's language (en | he):
#   create:  no language (English) | Hebrew | unknown language (422)
#   update:  change the language | null language (422)
#   lists:   /books, /series, /authors with ?language=he | en | unset (all)
#            | a bad language in the query (422)
#   series:  the same position is free in the other language
#   old db:  a table from before the column existed gets it; its books are English;
#            running twice is safe (this runs against Postgres in CI too)
from datetime import UTC, datetime

from sqlalchemy import Column, MetaData, Table, insert
from sqlmodel import Session, select

from app import db
from app.models import Book
from tests.conftest import make_test_engine


def create(client, title, language=None, **fields):
    body = {"title": title, "author": "Brandon Sanderson"} | fields
    if language is not None:
        body["language"] = language
    response = client.post("/books", json=body)
    assert response.status_code == 201, response.text
    return response.json()


def titles(client, path, **params):
    response = client.get(path, params=params)
    assert response.status_code == 200, response.text
    return [item.get("title", item.get("name")) for item in response.json()]


# --- create ---


def test_language_defaults_to_english(client):
    assert create(client, "Elantris")["language"] == "en"


def test_create_hebrew_book(client):
    book = create(client, "אלנטריס", language="he")

    assert book["language"] == "he"
    assert client.get(f"/books/{book['id']}").json()["title"] == "אלנטריס"


def test_unknown_language_is_422(client):
    response = client.post(
        "/books", json={"title": "Dune", "author": "Frank Herbert", "language": "fr"}
    )

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "language"]
    assert client.get("/books").json() == []


# --- update ---


def test_patch_changes_the_language(client):
    book = create(client, "אלנטריס")

    response = client.patch(f"/books/{book['id']}", json={"language": "he"})

    assert response.status_code == 200
    assert response.json()["language"] == "he"


def test_patch_null_language_is_422(client):
    book = create(client, "Elantris")

    response = client.patch(f"/books/{book['id']}", json={"language": None})

    assert response.status_code == 422
    assert client.get(f"/books/{book['id']}").json()["language"] == "en"


# --- lists ---


def test_books_filter_by_language(client):
    create(client, "Elantris")
    create(client, "אלנטריס", language="he")

    assert titles(client, "/books", language="he") == ["אלנטריס"]
    assert titles(client, "/books", language="en") == ["Elantris"]
    assert titles(client, "/books") == ["Elantris", "אלנטריס"]


def test_bad_language_in_query_is_422(client):
    assert client.get("/books", params={"language": "fr"}).status_code == 422


def test_series_filter_by_language(client):
    create(client, "Mistborn", series_name="Mistborn", series_position=1)
    create(client, "האימפריה האחרונה", "he", series_name="הערפילאים", series_position=1)

    assert titles(client, "/series", language="he") == ["הערפילאים"]
    assert titles(client, "/series", language="en") == ["Mistborn"]
    assert sorted(titles(client, "/series")) == ["Mistborn", "הערפילאים"]
    hebrew_only = client.get("/series/Mistborn", params={"language": "he"})
    assert hebrew_only.status_code == 404


def test_same_series_name_in_two_languages_is_two_series(client):
    create(client, "Book one", series_name="Saga", series_position=1)
    create(client, "ספר ראשון", "he", series_name="Saga", series_position=1)

    series = client.get("/series").json()

    assert [(item["name"], item["known_count"]) for item in series] == [
        ("Saga", 1),
        ("Saga", 1),
    ]


def test_authors_filter_by_language(client):
    create(client, "Elantris")
    create(client, "אלנטריס", "he", author="ברנדון סנדרסון")

    assert titles(client, "/authors", language="he") == ["ברנדון סנדרסון"]
    assert titles(client, "/authors", language="en") == ["Brandon Sanderson"]


# --- series slot ---


def test_same_position_is_free_in_the_other_language(client):
    create(client, "Mistborn", series_name="Mistborn", series_position=1)

    # the translation of the same book holds the same place in its own language
    create(client, "Mistborn בעברית", "he", series_name="Mistborn", series_position=1)

    taken = client.post(
        "/books",
        json={
            "title": "Another",
            "author": "B. S.",
            "series_name": "Mistborn",
            "series_position": 1,
        },
    )
    assert taken.status_code == 409


# --- old db ---


def make_old_table(engine):
    """The book table as it was before books had a language, holding one book."""
    old = MetaData()
    columns = [
        Column(column.name, column.type, primary_key=column.primary_key)
        for column in Book.__table__.columns  # type: ignore[attr-defined]
        if column.name != "language"
    ]
    table = Table("book", old, *columns)
    old.create_all(engine)
    now = datetime.now(UTC)
    with engine.begin() as connection:
        connection.execute(
            insert(table).values(
                title="Dune",
                author="Frank Herbert",
                status="finished",
                created_at=now,
                updated_at=now,
            )
        )


def test_old_table_gets_the_language_column(monkeypatch):
    engine = make_test_engine()
    Book.metadata.drop_all(engine)
    make_old_table(engine)
    monkeypatch.setattr(db, "engine", engine)

    db.create_db_and_tables()
    db.create_db_and_tables()  # a second start finds the column and does nothing

    with Session(engine) as session:
        books = session.exec(select(Book)).all()
        assert [(book.title, book.language) for book in books] == [("Dune", "en")]
    engine.dispose()
