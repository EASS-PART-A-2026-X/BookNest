# Testing strategy for adding a book, and editing one on its card (AppTest, fake
# backend).
#   add:     saved in the chosen language, a message and an empty form; the
#            library shows it at once
#            | 422 in words with the field name, the form keeps what was typed
#            | 409 is friendly | server down: nothing saved, the form is kept
#            | reply lost after sending: "may have been saved", the form is
#            kept and the library reads the list again
#            | fields follow the status
#            | 500 on save: a server bug, the form is kept | a reply that is not
#            a book: a clear message, the form is kept | 502 from the proxy on
#            save: "may have been saved"
#   edit:    "Edit the book" turns the card into the form, the cover on top;
#            Discard turns it back
#            | only the changed field is sent | no change sends nothing
#            | finishing a book celebrates | the book is gone (404) -> friendly
#            | 422 in words | 409 is friendly
#   delete:  the first click only asks | Cancel keeps the book | Yes deletes it
#            and goes home | server down: the book stays
#   covers:  pasting a link sends only that | "Edit cover" (beside the cover
#            in the form) moves the page down to the search, once, and searches the
#            title and author, shows each cover with its book, and "Use this
#            cover" saves it | the search can be changed | nothing found says
#            what to try | the current cover can't be chosen again | "Remove"
#            clears it | server down: a message, nothing saved
#   add cover: an empty spot waits | "Find a cover" searches the title and
#            author typed, and shows the best one with "Use this cover" | the
#            chosen cover fills the spot and is saved with the book | "Other
#            covers" shows the rest | nothing typed: asks for the title first
#            | nothing chosen: no cover is sent (the server looks for one)
#   empty:   an empty library links to the Add page
#   Hebrew:  errors and messages in Hebrew
# Most tests run in English (?lang=English); the last ones in Hebrew.
from pathlib import Path

import httpx
from streamlit.testing.v1 import AppTest

from api import Status
from tests.conftest import answer, book_json, on_writes, refuse

APP = str(Path(__file__).parent.parent / "streamlit_app.py")


def listed(at):
    """The All books list, as one string of HTML."""
    return "".join(e.value for e in at.html if 'class="brow"' in e.value)


def open_page(page, language="English"):
    at = AppTest.from_file(APP, default_timeout=30)
    if language is not None:
        at.query_params["lang"] = language
    at.run()
    at.switch_page(page).run()
    assert not at.exception, at.exception
    return at


def click(at, label):
    [button] = [b for b in at.button if b.label == label]
    button.click().run()
    assert not at.exception, at.exception
    return at


def callouts(elements):
    return [(e.title, e.value) for e in elements]


def add(name, round_=0):
    """The key of an Add-page field; each saved book starts a new round."""
    return f"add-{round_}-{name}"


def fill_add_form(at, title="Dune", author="Frank Herbert"):
    at.text_input(key=add("title")).input(title)
    at.text_input(key=add("author")).input(author)
    return at


def edit_card(book_id=1, **params):
    """The book card of `book_id`, turned into the edit form."""
    at = AppTest.from_file(APP, default_timeout=30)
    at.query_params["lang"] = "English"
    at.query_params["id"] = str(book_id)
    for name, value in params.items():
        at.query_params[name] = value
    at.run()
    at.switch_page("views/book.py").run()
    assert not at.exception, at.exception
    return click(at, "Edit the book")


# --- add ---


def test_add_book_saves_it_in_the_chosen_language_and_opens_its_card(
    fake_backend,
):
    at = open_page("views/add_book.py")
    fill_add_form(at)
    at.feedback(key=add("rating")).set_value(3)  # the 4th star

    click(at, "Add to library")

    [body] = fake_backend.sent("POST")
    assert body == {
        "title": "Dune",
        "author": "Frank Herbert",
        "status": "finished",
        "rating": 4,
        "language": "en",
    }
    assert [toast.value for toast in at.toast] == ["'Dune' was added"]
    # the new book's card, in the same language
    assert at.title[0].value == "Dune"
    assert at.query_params["id"] == "1"
    assert at.query_params["lang"] == "English"

    at.switch_page("views/library.py").run()
    assert "<h3>Dune</h3>" in listed(at)  # fresh, not cached
    at.switch_page("views/add_book.py").run()
    assert at.text_input(key=add("title", round_=1)).value == ""  # ready for the next


def test_add_book_shows_422_in_words_and_keeps_the_values(fake_backend):
    fake_backend.fail = answer(
        422,
        {
            "detail": [
                {
                    "loc": ["body", "title"],
                    "msg": "String should have at most 200 characters",
                    "type": "string_too_long",
                    "ctx": {"max_length": 200},
                }
            ]
        },
    )
    at = fill_add_form(open_page("views/add_book.py"), title="D" * 201)

    click(at, "Add to library")

    [(title, body)] = callouts(at.error)
    assert title == "A few things need fixing"
    assert body == "- **Title:** is too long (at most 200 characters)"
    assert at.text_input(key=add("title")).value == "D" * 201


def test_add_book_409_is_friendly(fake_backend):
    fake_backend.fail = answer(409, {"detail": "Position 1 in series 'Dune' is taken"})
    at = fill_add_form(open_page("views/add_book.py"))
    at.text_input(key=add("series_name")).input("Dune")
    at.number_input(key=add("series_position")).set_value(1)

    click(at, "Add to library")

    [(title, body)] = callouts(at.error)
    assert title == "That place is taken"
    assert "Number 1 in 'Dune' already belongs to another book" in body


def test_add_book_server_down_keeps_the_form(fake_backend):
    fake_backend.fail = refuse
    at = fill_add_form(open_page("views/add_book.py"))

    click(at, "Add to library")

    [(title, body)] = callouts(at.error)
    assert title == "Can't reach the BookNest server"
    assert "nothing was saved" in body
    assert at.text_input(key=add("title")).value == "Dune"


def test_lost_reply_says_may_have_been_saved_and_keeps_the_form(fake_backend):
    def save_then_lose_the_reply(request):
        fake_backend.fail = None  # the server does save it...
        fake_backend.handle(request)
        raise httpx.ReadTimeout("reply lost", request=request)  # ...the reply is lost

    at = fill_add_form(open_page("views/add_book.py"))
    fake_backend.fail = save_then_lose_the_reply

    click(at, "Add to library")

    [(title, body)] = callouts(at.warning)
    assert title == "This may have been saved"
    assert "check" in body
    assert not at.error
    assert at.text_input(key=add("title")).value == "Dune"
    # the library reads the list again, so it shows the book if it was saved
    at.switch_page("views/library.py").run()
    assert "<h3>Dune</h3>" in listed(at)


def test_add_book_500_says_server_bug_and_keeps_the_form(fake_backend):
    at = fill_add_form(open_page("views/add_book.py"))
    fake_backend.fail = on_writes(answer(500, {"detail": "Internal Server Error"}))

    click(at, "Add to library")

    [(title, _)] = callouts(at.error)
    assert title == "The server hit an error"
    assert at.text_input(key=add("title")).value == "Dune"


def test_add_book_reply_that_is_not_a_book_is_clear(fake_backend):
    at = fill_add_form(open_page("views/add_book.py"))
    fake_backend.fail = on_writes(answer(201, {"unexpected": "shape"}))

    click(at, "Add to library")

    [(title, _)] = callouts(at.error)
    assert title == "Something went wrong on the server"
    assert at.text_input(key=add("title")).value == "Dune"


def test_proxy_502_on_save_says_may_have_been_saved(fake_backend):
    at = fill_add_form(open_page("views/add_book.py"))
    fake_backend.fail = on_writes(answer(502, {"detail": "Bad Gateway"}))

    click(at, "Add to library")

    [(title, _)] = callouts(at.warning)
    assert title == "This may have been saved"
    assert not at.error


def test_fields_follow_the_status(fake_backend):
    at = open_page("views/add_book.py")
    assert at.feedback(key=add("rating"))  # finished: rating shown

    at.segmented_control(key=add("status")).set_value(Status.WANT_TO_READ).run()

    assert not at.get("feedback")
    assert not at.date_input
    assert not at.text_area


# --- the cover of a new book ---


def slot(at):
    [spot] = [e.value for e in at.html if 'class="cslot' in e.value]
    return spot


def test_add_shows_an_empty_spot_for_the_cover(fake_backend):
    at = open_page("views/add_book.py")

    assert "Waiting for a cover" in slot(at)
    assert "<img" not in slot(at)


def test_find_a_cover_shows_the_best_and_saves_the_chosen_one(fake_backend):
    fake_backend.cover_choices["Dune Frank Herbert"] = [
        choice(GOOGLE),
        choice(OPEN_LIBRARY, source="Open Library"),
    ]
    at = fill_add_form(open_page("views/add_book.py"))

    click(at, "Find a cover")
    assert at.text_input(key="add-0-cover-q").value == "Dune Frank Herbert"
    assert len(picker_covers(at)) == 1  # only the best one, until asked
    click(at, "Use this cover")

    assert f'src="{GOOGLE.replace("&", "&amp;")}"' in slot(at)  # the spot, at once
    assert at.text_input(key=add("cover_url")).value == GOOGLE
    assert not picker_covers(at)  # the search closes
    click(at, "Add to library")
    [sent] = fake_backend.sent("POST")
    assert sent["cover_url"] == GOOGLE


def test_other_covers_can_be_chosen(fake_backend):
    fake_backend.cover_choices["Dune Frank Herbert"] = [
        choice(GOOGLE),
        choice(OPEN_LIBRARY, source="Open Library"),
    ]
    at = click(fill_add_form(open_page("views/add_book.py")), "Find a cover")

    click(at, "Other covers (1)")
    assert len(picker_covers(at)) == 2
    at.button(key="add_use_1").click().run()

    assert at.text_input(key=add("cover_url")).value == OPEN_LIBRARY
    click(at, "Remove the cover")
    assert "Waiting for a cover" in slot(at)


def test_find_a_cover_with_nothing_typed_asks_for_the_title(fake_backend):
    at = click(open_page("views/add_book.py"), "Find a cover")

    assert [i.value for i in at.info] == [
        "Type the title and author first, then search."
    ]


def test_no_cover_chosen_sends_none(fake_backend):
    at = fill_add_form(open_page("views/add_book.py"))

    click(at, "Add to library")

    [sent] = fake_backend.sent("POST")
    assert "cover_url" not in sent  # the server looks for one by itself


# --- edit ---


def library_of_one(fake_backend, **fields):
    fake_backend.books = [book_json(1, "Dune", author="Frank Herbert", **fields)]


def test_edit_turns_the_card_into_the_form_and_cancel_back(fake_backend):
    fake_backend.books = [book_json(1, "Dune"), book_json(2, "Emma")]

    at = edit_card(2)

    assert at.text_input(key="edit-2-title").value == "Emma"
    assert not [b for b in at.button if b.label == "Edit the book"]
    # the cover stands at the top of the form, "Edit cover" beside it
    assert any(e.value.startswith('<div class="cover') for e in at.html)
    assert at.button(key="find_cover").label == "Edit cover"
    at.text_input(key="edit-2-title").input("Emma!").run()
    click(at, "Discard changes")

    assert not at.text_input  # the card again
    assert fake_backend.sent("PATCH") == []
    click(at, "Edit the book")  # starts again from what the server holds
    assert at.text_input(key="edit-2-r1-title").value == "Emma"


def test_edit_sends_only_the_changed_field(fake_backend):
    library_of_one(fake_backend, rating=3, genre="Science fiction")
    at = edit_card()

    at.feedback(key="edit-1-rating").set_value(4)  # the 5th star
    click(at, "Save changes")

    assert fake_backend.sent("PATCH") == [{"rating": 5}]
    assert [toast.value for toast in at.toast] == ["'Dune' was saved"]


def test_edit_without_changes_sends_nothing(fake_backend):
    library_of_one(fake_backend, rating=3)
    at = edit_card()

    click(at, "Save changes")

    assert fake_backend.sent("PATCH") == []
    assert [info.value for info in at.info] == ["Nothing changed"]


def test_finishing_a_book_celebrates(fake_backend):
    library_of_one(fake_backend, status="reading", started_at="2026-11-01")
    at = edit_card()

    at.segmented_control(key="edit-1-status").set_value(Status.FINISHED).run()
    click(at, "Save changes")

    assert fake_backend.sent("PATCH") == [{"status": "finished"}]
    assert [toast.value for toast in at.toast] == ["Well done! You finished 'Dune'"]
    assert at.get("balloons")


def test_genre_is_chosen_from_the_list(fake_backend):
    library_of_one(fake_backend)
    at = edit_card()

    at.selectbox(key="edit-1-genre").select("science_fiction").run()
    click(at, "Save changes")

    assert fake_backend.sent("PATCH") == [{"genre": "science_fiction"}]


def test_a_free_text_genre_from_before_the_list_is_no_change(fake_backend):
    # "Fantasy" typed before the list is the list's "fantasy": saving without
    # touching anything sends nothing, and the box shows it
    library_of_one(fake_backend, genre="Fantasy")
    at = edit_card()

    assert at.selectbox(key="edit-1-genre").value == "fantasy"
    click(at, "Save changes")

    assert fake_backend.sent("PATCH") == []


def test_pasting_a_cover_link_sends_only_that(fake_backend):
    library_of_one(fake_backend)
    at = edit_card()

    at.text_input(key="edit-1-cover_url").input("https://example.com/dune.jpg")
    click(at, "Save changes")

    assert fake_backend.sent("PATCH") == [{"cover_url": "https://example.com/dune.jpg"}]


GOOGLE = "https://books.google.com/books/content?id=a&printsec=frontcover&img=1"
OPEN_LIBRARY = "https://covers.openlibrary.org/b/id/9-L.jpg"


def choice(url, title="Dune", author="Frank Herbert", source="Google Books"):
    return {"url": url, "title": title, "author": author, "source": source}


def open_picker(fake_backend, **fields):
    library_of_one(fake_backend, **fields)
    at = edit_card()
    return click(at, "Edit cover")


def picker_covers(at):
    return [e.value for e in at.html if 'class="pick"' in e.value]


def test_choose_a_cover_searches_and_saves_the_chosen_one(fake_backend):
    fake_backend.cover_choices["Dune Frank Herbert"] = [
        choice(GOOGLE),
        choice(OPEN_LIBRARY, "Dune Messiah", source="Open Library"),
    ]
    at = open_picker(fake_backend)

    assert at.text_input(key="cover-q-1").value == "Dune Frank Herbert"
    shown = picker_covers(at)
    assert len(shown) == 2
    assert "Dune Messiah" in shown[1] and "Open Library" in shown[1]

    [_, second] = [b for b in at.button if b.label == "Use this cover"]
    second.click().run()

    assert fake_backend.sent("PATCH") == [{"cover_url": OPEN_LIBRARY}]
    assert [toast.value for toast in at.toast] == ["The cover of 'Dune' was updated"]
    assert at.text_input(key="edit-1-r1-cover_url").value == OPEN_LIBRARY
    click(at, "Save changes")  # the form holds the new link: nothing to send
    assert fake_backend.sent("PATCH") == [{"cover_url": OPEN_LIBRARY}]
    assert not picker_covers(at)  # the picker closes after a choice


def test_the_search_can_be_changed(fake_backend):
    fake_backend.cover_choices["Heartless Marissa Meyer"] = [
        choice(GOOGLE, "Heartless")
    ]
    at = open_picker(fake_backend)

    at.text_input(key="cover-q-1").input("Heartless Marissa Meyer")
    click(at, "Search")

    searched = [
        r.url.params["q"] for r in fake_backend.requests if r.url.path == "/covers"
    ]
    assert searched[-1] == "Heartless Marissa Meyer"
    assert "Heartless" in picker_covers(at)[0]


def test_nothing_found_says_what_to_try(fake_backend):
    at = open_picker(fake_backend)

    assert at.info[0].value.startswith("No covers found. Try the original title")
    assert not picker_covers(at)


def test_the_current_cover_cannot_be_chosen_again(fake_backend):
    fake_backend.cover_choices["Dune Frank Herbert"] = [choice(GOOGLE)]
    at = open_picker(fake_backend, cover_url=GOOGLE)

    [current] = [b for b in at.button if b.key == "picker_use_0"]
    assert current.label == "Current cover" and current.disabled


def test_change_cover_on_the_card_opens_the_picker(fake_backend):
    library_of_one(fake_backend)
    fake_backend.cover_choices["Dune Frank Herbert"] = [choice(GOOGLE)]
    at = AppTest.from_file(APP, default_timeout=30)
    at.query_params["lang"] = "English"
    at.query_params["id"] = "1"
    at.run()
    at.switch_page("views/book.py").run()

    click(at, "Add a cover")  # no form needed

    assert at.text_input(key="cover-q-1").value == "Dune Frank Herbert"
    assert len(picker_covers(at)) == 1
    click(at, "Use this cover")
    assert fake_backend.sent("PATCH") == [{"cover_url": GOOGLE}]


def scrolls(at):
    """The script that moves the page down to the cover search (a tiny frame)."""
    return [e for e in at.get("iframe") if "scrollIntoView" in e.proto.srcdoc]


def test_edit_cover_moves_the_page_down_to_the_search_once(fake_backend):
    library_of_one(fake_backend)
    at = edit_card()
    assert not scrolls(at)

    click(at, "Edit cover")
    [scroll] = scrolls(at)  # down to the cover search
    first = scroll.proto.srcdoc

    at.text_input(key="cover-q-1").input("Dune").run()
    assert not scrolls(at)  # searching again leaves the page where it is

    click(at, "Edit cover")  # already open, scrolled away: down to it again
    [again] = scrolls(at)
    assert again.proto.srcdoc != first  # a new frame, so its script runs again


def test_an_old_change_cover_link_opens_the_picker_once(fake_backend):
    library_of_one(fake_backend)
    fake_backend.cover_choices["Dune Frank Herbert"] = [choice(GOOGLE)]
    at = AppTest.from_file(APP, default_timeout=30)
    at.query_params["lang"] = "English"
    at.query_params["id"] = "1"
    at.query_params["cover"] = "1"
    at.run()
    at.switch_page("views/book.py").run()

    assert len(picker_covers(at)) == 1
    assert "cover" not in at.query_params  # once: a reload does not reopen it


def test_a_hebrew_search_with_nothing_offers_english(fake_backend):
    fake_backend.books = [book_json(1, "חסרת לב", author="מאריסה מאייר")]
    fake_backend.cover_choices["Heartless Marissa Meyer"] = [
        choice(GOOGLE, "Heartless", "Marissa Meyer")
    ]
    at = click(edit_card(), "Edit cover")
    assert not picker_covers(at)

    at.text_input(key="cover-en-1").input("Heartless Marissa Meyer")
    click(at, "Search in English")

    assert at.text_input(key="cover-q-1").value == "Heartless Marissa Meyer"
    assert "Heartless" in picker_covers(at)[0]
    click(at, "Use this cover")  # saved to the Hebrew book
    assert fake_backend.sent("PATCH") == [{"cover_url": GOOGLE}]


def test_an_english_search_with_nothing_has_no_english_box(fake_backend):
    at = open_picker(fake_backend)

    assert at.info  # "No covers found"
    assert not [b for b in at.button if b.label == "Search in English"]


def test_remove_the_cover(fake_backend):
    at = open_picker(fake_backend, cover_url=GOOGLE)

    click(at, "Remove the cover (back to the drawn one)")

    assert fake_backend.sent("PATCH") == [{"cover_url": None}]
    assert [toast.value for toast in at.toast] == ["The cover of 'Dune' was removed"]


def test_choose_a_cover_with_the_server_down(fake_backend):
    fake_backend.cover_choices["Dune Frank Herbert"] = [choice(GOOGLE)]
    at = open_picker(fake_backend)
    fake_backend.fail = refuse

    [use] = [b for b in at.button if b.label == "Use this cover"]
    use.click().run()

    assert not at.exception
    assert at.error[0].title == "Can't reach the BookNest server"


def test_edit_a_book_that_is_gone_is_friendly(fake_backend):
    library_of_one(fake_backend, rating=3)
    at = edit_card()
    fake_backend.books.clear()  # deleted in another window

    at.feedback(key="edit-1-rating").set_value(4)
    click(at, "Save changes")

    [(title, body)] = callouts(at.error)
    assert title == "This book is gone"
    assert "deleted in another window" in body


def test_edit_shows_422_in_words(fake_backend):
    library_of_one(fake_backend, rating=3)
    at = edit_card()
    fake_backend.fail = on_writes(
        answer(
            422,
            {
                "detail": [
                    {
                        "loc": ["body", "title"],
                        "msg": "String should have at least 1 character",
                        "type": "string_too_short",
                        "ctx": {"min_length": 1},
                    }
                ]
            },
        )
    )

    at.feedback(key="edit-1-rating").set_value(4)
    click(at, "Save changes")

    [(title, body)] = callouts(at.error)
    assert title == "A few things need fixing"
    assert body.startswith("- **Title:**")


def test_edit_409_is_friendly(fake_backend):
    library_of_one(fake_backend, series_name="Dune", series_position=2)
    at = edit_card()
    fake_backend.fail = on_writes(answer(409, {"detail": "Position 1 is taken"}))

    at.number_input(key="edit-1-series_position").set_value(1)
    click(at, "Save changes")

    [(title, _)] = callouts(at.error)
    assert title == "That place is taken"


# --- delete ---


def test_delete_needs_confirmation(fake_backend):
    library_of_one(fake_backend)
    at = edit_card()

    click(at, "Delete")
    assert fake_backend.sent("DELETE") == []  # the first click only asks
    assert "Delete 'Dune'? This can't be undone." in at.warning[0].value

    click(at, "Cancel")
    assert fake_backend.sent("DELETE") == []
    assert not at.warning

    click(at, "Delete")
    click(at, "Yes, delete")
    assert len(fake_backend.sent("DELETE")) == 1
    assert fake_backend.books == []
    assert [toast.value for toast in at.toast] == ["'Dune' was deleted"]


def test_after_delete_the_home_page_opens(fake_backend):
    fake_backend.books = [book_json(1, "Dune"), book_json(2, "Emma")]
    at = edit_card()

    click(at, "Delete")
    click(at, "Yes, delete")

    assert [b["title"] for b in fake_backend.books] == ["Emma"]
    assert not at.text_input  # no form: the home page
    assert "Dune" not in str([e.value for e in at.markdown])


def test_delete_with_the_server_down_keeps_the_book(fake_backend):
    library_of_one(fake_backend)
    at = edit_card()
    fake_backend.fail = on_writes(refuse)

    click(at, "Delete")
    click(at, "Yes, delete")

    [(title, _)] = callouts(at.error)
    assert title == "Can't reach the BookNest server"
    assert len(fake_backend.books) == 1
    assert not at.toast


# --- empty ---


def test_empty_library_links_to_the_add_page(fake_backend):
    at = open_page("views/library.py")

    [(title, _)] = callouts(at.info)
    assert title == "No books yet"
    # One in the top row of every page, one in the empty library itself
    links = [link.proto.page for link in at.get("page_link")]
    assert links == ["add_book", "add_book"]


# --- Hebrew ---


def test_hebrew_messages(fake_backend):
    fake_backend.fail = answer(
        422,
        {
            "detail": [
                {
                    "loc": ["body", "rating"],
                    "msg": "Input should be less than or equal to 5",
                    "type": "less_than_equal",
                    "ctx": {"le": 5},
                }
            ]
        },
    )
    at = fill_add_form(open_page("views/add_book.py", language=None), "שם הרוח")

    click(at, "הוספה לספרייה")

    [(title, body)] = callouts(at.error)
    assert title == "צריך לתקן כמה דברים"
    assert body == "- **דירוג:** חייב להיות לכל היותר 5"
    [body_sent] = fake_backend.sent("POST")
    assert body_sent["language"] == "he"
