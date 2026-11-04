# Testing strategy for the /books API — HTTP only, so it survives the move to a DB.
#   create:  valid | invalid (nothing stored) | reading (start date filled)
#            | finished (no date filled) | explicit date (wins)
#   read:    empty list | after create | filtered | bad query | missing id
#   update:  partial | edit rating and review | null clears an optional field
#            | null on a required field | breaks a cross-field rule (book unchanged)
#            | reading -> finished (finish date filled) | missing id
#   delete:  existing (then gone) | missing id
#   series:  same position | same position, other letter case | other position
from datetime import date, timedelta

TODAY = date.today().isoformat()
LAST_WEEK = (date.today() - timedelta(days=7)).isoformat()


def create(client, **fields):
    response = client.post(
        "/books", json={"title": "Dune", "author": "Frank Herbert"} | fields
    )
    assert response.status_code == 201, response.text
    return response.json()


# --- create ---


def test_create_returns_201_and_the_book(client):
    response = client.post("/books", json={"title": "Dune", "author": "Frank Herbert"})

    assert response.status_code == 201
    body = response.json()
    assert body["id"] == 1
    assert body["title"] == "Dune"
    assert body["status"] == "finished"
    assert body["reading_days"] is None
    assert body["created_at"] == body["updated_at"]


def test_invalid_book_returns_422_and_is_not_stored(client):
    response = client.post("/books", json={"title": "", "author": "A", "rating": 9})

    assert response.status_code == 422
    fields = {tuple(err["loc"]) for err in response.json()["detail"]}
    assert fields == {("body", "title"), ("body", "rating")}
    assert client.get("/books").json() == []


def test_cross_field_rule_returns_422(client):
    response = client.post(
        "/books", json={"title": "T", "author": "A", "status": "reading", "rating": 4}
    )

    assert response.status_code == 422
    assert "rating is allowed only for finished books" in response.text


def test_new_reading_book_starts_today(client):
    book = create(client, status="reading")

    assert book["started_at"] == TODAY
    assert book["finished_at"] is None


def test_new_finished_book_gets_no_date(client):
    book = create(client, status="finished")

    assert book["started_at"] is None
    assert book["finished_at"] is None


def test_explicit_date_wins(client):
    book = create(client, status="reading", started_at=LAST_WEEK)

    assert book["started_at"] == LAST_WEEK


# --- read ---


def test_list_is_empty_at_first(client):
    response = client.get("/books")

    assert response.status_code == 200
    assert response.json() == []


def test_list_and_get_return_created_books(client):
    first = create(client, title="Dune")
    create(client, title="Emma", author="Jane Austen")

    titles = [book["title"] for book in client.get("/books").json()]
    assert titles == ["Dune", "Emma"]
    assert client.get(f"/books/{first['id']}").json() == first


def test_list_filters_by_status_and_author(client):
    create(client, title="Dune")
    create(client, title="Emma", author="Jane Austen", status="reading")

    reading = client.get("/books", params={"status": "reading"}).json()
    by_author = client.get("/books", params={"author": "jane austen"}).json()

    assert [book["title"] for book in reading] == ["Emma"]
    assert [book["title"] for book in by_author] == ["Emma"]


def test_list_rejects_bad_query(client):
    assert client.get("/books", params={"limit": 101}).status_code == 422
    assert client.get("/books", params={"status": "done"}).status_code == 422


def test_get_missing_book_returns_404(client):
    response = client.get("/books/999")

    assert response.status_code == 404
    assert response.json() == {"detail": "Book not found"}


# --- update ---


def test_patch_changes_only_sent_fields(client):
    book = create(client, genre="Sci-fi")

    response = client.patch(f"/books/{book['id']}", json={"title": "Dune Messiah"})

    assert response.status_code == 200
    body = response.json()
    assert body["title"] == "Dune Messiah"
    assert body["author"] == "Frank Herbert"
    assert body["genre"] == "Sci-fi"
    assert body["created_at"] == book["created_at"]
    assert body["updated_at"] >= book["updated_at"]


def test_patch_edits_rating_and_review(client):
    book = create(client, rating=3, review="Good.")

    first = client.patch(f"/books/{book['id']}", json={"rating": 5})
    second = client.patch(f"/books/{book['id']}", json={"review": "Even better twice."})

    assert first.json()["rating"] == 5
    assert second.json()["rating"] == 5
    assert second.json()["review"] == "Even better twice."


def test_patch_null_clears_an_optional_field(client):
    book = create(client, rating=4, review="Nice")

    body = client.patch(f"/books/{book['id']}", json={"review": None}).json()

    assert body["review"] is None
    assert body["rating"] == 4


def test_patch_null_on_required_field_returns_422(client):
    book = create(client)

    response = client.patch(f"/books/{book['id']}", json={"title": None})

    assert response.status_code == 422
    assert client.get(f"/books/{book['id']}").json()["title"] == "Dune"


def test_patch_breaking_a_rule_returns_422_and_keeps_the_book(client):
    book = create(client, status="reading")

    response = client.patch(f"/books/{book['id']}", json={"rating": 5})

    assert response.status_code == 422
    assert "rating is allowed only for finished books" in response.text
    assert client.get(f"/books/{book['id']}").json() == book


def test_finishing_a_book_sets_finished_at_today(client):
    book = create(client, status="reading", started_at=LAST_WEEK)

    body = client.patch(f"/books/{book['id']}", json={"status": "finished"}).json()

    assert body["started_at"] == LAST_WEEK
    assert body["finished_at"] == TODAY
    assert body["reading_days"] == 8


def test_patch_missing_book_returns_404(client):
    response = client.patch("/books/999", json={"title": "X"})

    assert response.status_code == 404


# --- delete ---


def test_delete_returns_204_then_the_book_is_gone(client):
    book = create(client)

    response = client.delete(f"/books/{book['id']}")

    assert response.status_code == 204
    assert response.content == b""
    assert client.get(f"/books/{book['id']}").status_code == 404


def test_delete_missing_book_returns_404(client):
    assert client.delete("/books/999").status_code == 404


# --- series ---


def test_same_series_position_returns_409(client):
    create(client, title="Mistborn", series_name="Mistborn", series_position=1)

    response = client.post(
        "/books",
        json={
            "title": "Other",
            "author": "A",
            "series_name": "mistborn",
            "series_position": 1,
        },
    )

    assert response.status_code == 409
    assert "already taken" in response.json()["detail"]
    assert len(client.get("/books").json()) == 1


def test_other_series_position_is_allowed(client):
    create(client, title="Mistborn", series_name="Mistborn", series_position=1)

    book = create(
        client, title="The Well of Ascension", series_name="Mistborn", series_position=2
    )

    assert book["series_position"] == 2


def test_patch_into_a_taken_position_returns_409(client):
    create(client, title="One", series_name="S", series_position=1)
    two = create(client, title="Two", series_name="S", series_position=2)

    response = client.patch(f"/books/{two['id']}", json={"series_position": 1})

    assert response.status_code == 409
    assert client.get(f"/books/{two['id']}").json()["series_position"] == 2


def test_patch_a_book_keeps_its_own_position(client):
    one = create(client, title="One", series_name="S", series_position=1)

    response = client.patch(f"/books/{one['id']}", json={"rating": 4})

    assert response.status_code == 200
