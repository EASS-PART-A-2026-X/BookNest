# Testing strategy for /series — HTTP only, like test_books.py.
#   list:    empty | book without a series | counts | letter case groups one series
#            | only summary fields | sorted by name
#   order:   by position, books without a position last
#   next:    the book being read | else the lowest want_to_read | never unreleased
#            | none when everything is finished
#   gaps:    missing positions below the highest known one
#   detail:  name with spaces | any letter case | unknown -> 404
#   changes: the view follows PATCH and DELETE
#   seed:    the demo library gives the expected two series, in each language
from app.seed import seed_if_empty


def create(client, title, status="finished", series="Mistborn", position=None):
    body = {"title": title, "author": "Brandon Sanderson", "status": status}
    body |= {"series_name": series, "series_position": position}
    response = client.post("/books", json=body)
    assert response.status_code == 201, response.text
    return response.json()


def titles(books):
    return [book["title"] for book in books]


def only_series(client):
    [series] = client.get("/series").json()
    return series


# --- list ---


def test_series_list_is_empty_at_first(client):
    response = client.get("/series")

    assert response.status_code == 200
    assert response.json() == []


def test_book_without_series_is_not_listed(client):
    create(client, "Elantris", series=None)

    assert client.get("/series").json() == []


def test_series_summary_counts(client):
    create(client, "One", "finished", position=1)
    create(client, "Two", "want_to_read", position=2)
    create(client, "Three", "unreleased", position=3)

    series = only_series(client)

    assert series["name"] == "Mistborn"
    assert series["read_count"] == 1
    assert series["known_count"] == 3
    assert series["missing_count"] == 1
    assert series["upcoming_count"] == 1
    assert series["next_to_read"]["title"] == "Two"


def test_series_names_group_case_insensitively(client):
    create(client, "One", position=1)
    create(client, "Two", series="mistborn", position=2)

    series = only_series(client)

    assert series["known_count"] == 2
    assert series["name"] == "Mistborn"  # the name of the first book


def test_list_sends_only_the_summary(client):
    create(client, "One", position=1)

    assert "books" not in only_series(client)


def test_series_are_sorted_by_name(client):
    create(client, "Z", series="zebra")
    create(client, "A", series="Apple")

    assert [s["name"] for s in client.get("/series").json()] == ["Apple", "zebra"]


# --- order ---


def test_books_are_in_position_order(client):
    create(client, "No position")
    create(client, "Three", position=3)
    create(client, "One", position=1)

    books = client.get("/series/Mistborn").json()["books"]

    assert titles(books) == ["One", "Three", "No position"]


# --- next ---


def test_next_to_read_is_the_book_being_read(client):
    create(client, "One", "want_to_read", position=1)
    create(client, "Two", "reading", position=2)

    assert only_series(client)["next_to_read"]["title"] == "Two"


def test_next_to_read_falls_back_to_lowest_want_to_read(client):
    create(client, "Three", "want_to_read", position=3)
    create(client, "Two", "want_to_read", position=2)

    assert only_series(client)["next_to_read"]["title"] == "Two"


def test_unreleased_book_is_never_next(client):
    create(client, "One", "finished", position=1)
    create(client, "Two", "unreleased", position=2)

    assert only_series(client)["next_to_read"] is None


def test_finished_series_has_no_next(client):
    create(client, "One", position=1)
    create(client, "Two", position=2)

    series = only_series(client)

    assert series["next_to_read"] is None
    assert series["read_count"] == series["known_count"] == 2


# --- gaps ---


def test_missing_positions(client):
    create(client, "One", position=1)
    create(client, "Four", "unreleased", position=4)

    assert only_series(client)["missing_positions"] == [2, 3]


# --- detail ---


def test_series_detail_with_spaces_in_name(client):
    create(client, "The Name of the Wind", series="The Kingkiller Chronicle")

    response = client.get("/series/The Kingkiller Chronicle")

    assert response.status_code == 200
    assert titles(response.json()["books"]) == ["The Name of the Wind"]


def test_series_detail_any_letter_case(client):
    create(client, "One", position=1)
    create(client, "Two", "want_to_read", position=2)
    create(client, "Three", "unreleased", position=3)

    detail = client.get("/series/MISTBORN").json()

    assert detail["name"] == "Mistborn"
    assert titles(detail["missing"]) == ["Two"]
    assert titles(detail["upcoming"]) == ["Three"]


def test_unknown_series_returns_404(client):
    create(client, "One")

    response = client.get("/series/Nope")

    assert response.status_code == 404
    assert response.json() == {"detail": "Series not found"}


# --- changes ---


def test_series_view_follows_edit_and_delete(client):
    one = create(client, "One", "reading", position=1)
    two = create(client, "Two", "want_to_read", position=2)

    client.patch(f"/books/{one['id']}", json={"status": "finished"})
    assert only_series(client)["next_to_read"]["title"] == "Two"

    client.delete(f"/books/{two['id']}")
    assert only_series(client)["known_count"] == 1

    client.delete(f"/books/{one['id']}")
    assert client.get("/series").json() == []


# --- seed ---


def test_seed_series_view(client, session):
    seed_if_empty(session)  # the same database the client reads

    mistborn, kingkiller = client.get("/series", params={"language": "en"}).json()

    assert (mistborn["name"], mistborn["read_count"], mistborn["known_count"]) == (
        "Mistborn",
        1,
        3,
    )
    assert mistborn["next_to_read"]["title"] == "The Well of Ascension"
    assert kingkiller["name"] == "The Kingkiller Chronicle"
    assert kingkiller["next_to_read"] is None
    assert kingkiller["missing_positions"] == [2]
    assert kingkiller["upcoming_count"] == 1


def test_seed_series_view_in_hebrew(client, session):
    seed_if_empty(session)

    series = client.get("/series", params={"language": "he"}).json()

    summary = {
        item["name"]: (item["read_count"], item["known_count"]) for item in series
    }
    assert summary == {"הערפילאים": (1, 3), "רשומות קוטל המלך": (1, 2)}
    mistborn = next(item for item in series if item["name"] == "הערפילאים")
    assert mistborn["next_to_read"]["title"] == "באר האלוהות"
