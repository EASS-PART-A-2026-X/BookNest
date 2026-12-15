# End-to-end: a real browser, the real Streamlit site, the real API and a real
# (temporary) database. Every change must survive a page reload (E2.1).
#   crud:     add -> reload -> edit -> reload -> delete -> reload
#   windows:  "I started a new book" saves it under "Reading now" | "I finished
#             it" saves the stars and the review (AppTest can't click inside a
#             window, so this is the only test of those saves)
#   Hebrew:   one library: a book added in Hebrew shows in Hebrew and in English
# Each test makes its own book with a unique title, so the order doesn't matter.
# Labels come from i18n.t(), so rewording a button doesn't break a test.
import re
import uuid

from playwright.sync_api import Page, expect

from api import Status
from i18n import STATUS_LABELS, Lang, t


def unique(title: str) -> str:
    return f"{title} {uuid.uuid4().hex[:6]}"


def open_page(page: Page, base_url: str, path: str, lang: Lang, **params: str) -> None:
    query = {"lang": "English"} if lang == "en" else {}
    query |= params
    url = f"{base_url}/{path}"
    if query:
        url += "?" + "&".join(f"{k}={v}" for k, v in query.items())
    page.goto(url)
    expect(page.get_by_test_id("stApp")).to_be_visible()


def add_book(page: Page, base_url: str, title: str, lang: Lang) -> str:
    """Add a book on the Add page; returns its id (the card opens after saving)."""
    open_page(page, base_url, "add_book", lang)
    page.get_by_label(t("field.title", lang)).fill(title)
    page.get_by_label(t("field.author", lang)).fill("Test Author")
    page.get_by_role("button", name=t("add.save", lang)).click()
    expect(page.get_by_role("heading", name=title)).to_be_visible()
    match = re.search(r"[?&]id=(\d+)", page.url)
    assert match, page.url
    return match.group(1)


def in_library(page: Page, base_url: str, title: str, lang: Lang) -> None:
    open_page(page, base_url, "library", lang)
    expect(page.get_by_text(t("nav.library", lang)).first).to_be_visible()


def test_add_edit_delete_survive_a_reload(page: Page, base_url: str) -> None:
    title = unique("Dune")

    # add
    book_id = add_book(page, base_url, title, "en")
    page.reload()
    expect(page.get_by_role("heading", name=title)).to_be_visible()
    in_library(page, base_url, title, "en")
    expect(page.get_by_text(title)).to_be_visible()

    # edit, on the book's own card: the genre, chosen from the list
    open_page(page, base_url, "book", "en", id=book_id)
    page.get_by_role("button", name=t("book.edit_all", "en")).click()
    genre = page.get_by_role("combobox", name=t("field.genre", "en"))
    genre.click()
    genre.fill("Science")
    genre.press("Enter")
    page.get_by_role("button", name=t("edit.save", "en")).click()
    expect(page.get_by_text(t("edit.done", "en", title=title))).to_be_visible()
    open_page(page, base_url, "book", "en", id=book_id)
    page.reload()
    expect(page.get_by_text("Science fiction")).to_be_visible()

    # delete
    open_page(page, base_url, "book", "en", id=book_id)
    page.get_by_role("button", name=t("book.edit_all", "en")).click()
    page.get_by_role("button", name=t("delete.button", "en"), exact=True).click()
    page.get_by_role("button", name=t("delete.yes", "en")).click()
    expect(page.get_by_text(t("delete.done", "en", title=title))).to_be_visible()
    in_library(page, base_url, title, "en")
    page.reload()
    expect(page.get_by_text(t("nav.library", "en")).first).to_be_visible()
    expect(page.get_by_text(title)).to_have_count(0)


def test_start_and_finish_windows_save(page: Page, base_url: str) -> None:
    title = unique("Mistborn")
    add_book(page, base_url, unique("Elantris"), "en")  # an empty home has no shelf

    # "I started a new book", from the "Reading now" card of the home page
    open_page(page, base_url, "", "en")
    page.locator(".st-key-quick_start button").click()
    window = page.get_by_role("dialog")
    window.get_by_label(t("field.title", "en")).fill(title)
    window.get_by_label(t("field.author", "en")).fill("Brandon Sanderson")
    window.get_by_role("button", name=t("quick.save", "en"), exact=True).click()
    expect(window).to_have_count(0)
    page.reload()
    expect(page.get_by_text(title).first).to_be_visible()

    # its card: "I finished it!" with 4 stars and a review
    cover = page.locator('[class*="st-key-mini_"]', has_text=title).first
    link = cover.locator("a").first.get_attribute("href")
    found = re.search(r"id=(\d+)", link or "")
    assert found, link
    open_page(page, base_url, "book", "en", id=found.group(1))
    expect(page.get_by_role("heading", name=title)).to_be_visible()
    page.locator(".st-key-book_finish button").click()
    window = page.get_by_role("dialog")
    window.get_by_role("radio", name="4 out of 5 stars").click()
    window.get_by_label(t("field.review", "en")).fill("A heist with metal magic.")
    window.get_by_role("button", name=t("quick.save_finish", "en")).click()
    expect(window).to_have_count(0)

    page.reload()
    expect(page.get_by_role("heading", name=title)).to_be_visible()
    expect(page.get_by_text(STATUS_LABELS["en"][Status.FINISHED]).first).to_be_visible()
    expect(page.get_by_role("img", name=t("book.rated", "en", n=4))).to_be_visible()
    expect(page.get_by_text("A heist with metal magic.")).to_be_visible()


def test_a_hebrew_book_shows_in_both_languages(page: Page, base_url: str) -> None:
    title = unique("השם של הרוח")

    add_book(page, base_url, title, "he")

    in_library(page, base_url, title, "he")
    expect(page.get_by_text(title)).to_be_visible()
    in_library(page, base_url, title, "en")  # the button changes the words only
    expect(page.get_by_text(title)).to_be_visible()
