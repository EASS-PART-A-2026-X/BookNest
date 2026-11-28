# Testing strategy for genres.py:
#   code:    a code | free text from before the list, in English, in Hebrew, in
#            any case | unknown free text stays as written | empty -> None
#   label:   a code in each language | free text as written | none
#   options: every code | plus a book's own free text, so it is not lost
#   list:    every genre has both languages | "other" is last
import pytest

from genres import GENRES, genre_code, genre_label, genre_options


@pytest.mark.parametrize(
    ("value", "code"),
    [
        ("fantasy", "fantasy"),
        ("Fantasy", "fantasy"),
        (" FANTASY ", "fantasy"),
        ("פנטזיה", "fantasy"),
        ("Sci-Fi", "science_fiction"),
        ("Cookbooks", "Cookbooks"),
        ("", None),
        ("  ", None),
        (None, None),
    ],
)
def test_genre_code(value, code):
    assert genre_code(value) == code


def test_genre_label():
    assert genre_label("fantasy", "he") == "פנטזיה"
    assert genre_label("Fantasy", "he") == "פנטזיה"
    assert genre_label("פנטזיה", "en") == "Fantasy"
    assert genre_label("Cookbooks", "he") == "Cookbooks"
    assert genre_label(None, "en") is None


def test_options_keep_a_books_own_genre():
    assert genre_options(None) == list(GENRES)
    assert genre_options("Fantasy") == list(GENRES)  # a known one: its code
    assert genre_options("Cookbooks") == [*GENRES, "Cookbooks"]


def test_every_genre_has_both_languages_and_other_is_last():
    for labels in GENRES.values():
        assert labels["he"] and labels["en"]
    assert list(GENRES)[-1] == "other"
