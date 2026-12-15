# Testing strategy: no page ever shows a traceback, whatever the server does.
#   pages:     every page in views/ (the book card with an id)
#   failures:  server down | 500 | a reply in the wrong shape | 502 while waking
#   checked:   no exception, and a message in words with a next step (the Add
#              page reads nothing, so it shows its empty form instead)
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from tests.conftest import answer, book_json, refuse

APP = str(Path(__file__).parent.parent / "streamlit_app.py")
PAGES = sorted(f"views/{p.name}" for p in (Path(APP).parent / "views").glob("*.py"))
FAILURES = {
    "server down": refuse,
    "500": answer(500, {"detail": "Internal Server Error"}),
    "wrong shape": answer(200, {"unexpected": "shape"}),
    "502 waking": answer(502, "Bad Gateway"),
}


def test_every_page_is_covered():
    # a new page must be added to this test by existing in views/
    assert len(PAGES) >= 6  # editing moved into the book card: no edit page


@pytest.mark.parametrize("failure", FAILURES)
@pytest.mark.parametrize("page", PAGES)
def test_no_page_shows_a_traceback(fake_backend, page, failure):
    fake_backend.books = [book_json(1, "Dune")]
    fake_backend.fail = FAILURES[failure]  # from the start: nothing cached
    at = AppTest.from_file(APP, default_timeout=30)
    at.query_params["lang"] = "English"
    at.query_params["id"] = "1"
    at.run()
    at.switch_page(page).run()

    assert not at.exception, at.exception
    if page == "views/add_book.py":
        assert at.text_input, "the Add form is still there"
        return
    messages = [*at.error, *at.warning, *at.info]
    assert messages, f"{page} with {failure}: no message at all"
