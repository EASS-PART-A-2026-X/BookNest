# Testing strategy for /authors and app/authors.py.
#   rule:    is_favorite at its boundaries (2 rated books, average 4.0), no average
#            | two books read but only one rated is not enough
#   list:    empty | no finished book | only finished books count | letter case
#   average: ignores unrated books | null when nothing is rated | rounded for display
#            | the rule sees the exact average, not the rounded one
#   order:   books read, then average (none last), then name
#   changes: the view follows PATCH and DELETE
#   seed:    the demo library gives one favorite, in each language
import pytest

from app.authors import is_favorite
from app.seed import seed_if_empty


def create(client, author="Brandon Sanderson", status="finished", rating=None):
    body = {"title": "A book", "author": author, "status": status, "rating": rating}
    response = client.post("/books", json=body)
    assert response.status_code == 201, response.text
    return response.json()


def authors(client):
    response = client.get("/authors")
    assert response.status_code == 200
    return response.json()


# --- rule ---


@pytest.mark.parametrize(
    ("rated_count", "average", "expected"),
    [
        (2, 4.0, True),  # both boundaries reached
        (5, 5.0, True),
        (1, 5.0, False),  # one rated book is not enough
        (3, 3.9, False),  # average just below
        (0, None, False),  # read but never rated
    ],
)
def test_favorite_rule_boundaries(rated_count, average, expected):
    assert is_favorite(rated_count, average) is expected


def test_two_books_read_but_one_rated_is_not_a_favorite(client):
    create(client, rating=5)
    create(client, rating=None)

    [author] = authors(client)

    assert (author["books_read"], author["rated_count"]) == (2, 1)
    assert author["is_favorite"] is False


# --- list ---


def test_authors_list_is_empty_at_first(client):
    assert authors(client) == []


def test_author_with_no_finished_book_is_not_listed(client):
    create(client, status="reading")
    create(client, status="want_to_read")

    assert authors(client) == []


def test_counts_only_finished_books(client):
    create(client, rating=5)
    create(client, status="reading")

    [author] = authors(client)

    assert author == {
        "rank": 1,
        "name": "Brandon Sanderson",
        "books_read": 1,
        "average_rating": 5.0,
        "rated_count": 1,
        "is_favorite": False,
    }


def test_authors_group_case_insensitively(client):
    create(client, "Brandon Sanderson", rating=5)
    create(client, "brandon sanderson", rating=4)

    [author] = authors(client)

    assert author["books_read"] == 2
    assert author["name"] == "Brandon Sanderson"  # from the first book added


# --- average ---


def test_average_ignores_unrated_books(client):
    create(client, rating=4)
    create(client, rating=None)

    [author] = authors(client)

    assert author["average_rating"] == 4.0
    assert author["rated_count"] == 1
    assert author["books_read"] == 2


def test_average_is_null_when_nothing_is_rated(client):
    create(client)
    create(client)

    [author] = authors(client)

    assert author["average_rating"] is None
    assert author["is_favorite"] is False


def test_average_is_rounded_for_display(client):
    for rating in (5, 4, 4):
        create(client, rating=rating)

    assert authors(client)[0]["average_rating"] == 4.3  # 13 / 3


def test_rule_uses_the_exact_average(client):
    # 79 / 20 = 3.95: shown as 4.0, but still below the favorite line
    for rating in [4] * 19 + [3]:
        create(client, rating=rating)

    [author] = authors(client)

    assert author["average_rating"] == 4.0
    assert author["is_favorite"] is False


# --- order ---


def test_ranked_by_books_read_then_average_then_name(client):
    create(client, "Most read", rating=3)
    create(client, "Most read", rating=3)
    create(client, "Best rated", rating=5)
    create(client, "Unrated")
    create(client, "Also best rated", rating=5)

    ranking = [(a["rank"], a["name"]) for a in authors(client)]

    assert ranking == [
        (1, "Most read"),
        (2, "Also best rated"),
        (3, "Best rated"),
        (4, "Unrated"),
    ]


# --- changes ---


def test_view_follows_edit_and_delete(client):
    one = create(client, rating=5)
    two = create(client, rating=4)
    assert authors(client)[0]["is_favorite"] is True

    client.patch(f"/books/{two['id']}", json={"rating": 1})
    assert authors(client)[0]["is_favorite"] is False

    client.delete(f"/books/{two['id']}")
    client.delete(f"/books/{one['id']}")
    assert authors(client) == []


# --- seed ---


def test_seed_authors_view(client, session):
    seed_if_empty(session)  # the same database the client reads

    sanderson, rothfuss = client.get("/authors", params={"language": "en"}).json()

    assert (sanderson["name"], sanderson["books_read"]) == ("Brandon Sanderson", 2)
    assert sanderson["average_rating"] == 4.5
    assert sanderson["is_favorite"] is True
    assert (rothfuss["name"], rothfuss["books_read"]) == ("Patrick Rothfuss", 1)
    assert rothfuss["is_favorite"] is False


def test_seed_authors_view_in_hebrew(client, session):
    seed_if_empty(session)

    sanderson, rothfuss = client.get("/authors", params={"language": "he"}).json()

    assert (sanderson["name"], sanderson["is_favorite"]) == ("ברנדון סנדרסון", True)
    assert (rothfuss["name"], rothfuss["is_favorite"]) == ("פטריק רותפס", False)
