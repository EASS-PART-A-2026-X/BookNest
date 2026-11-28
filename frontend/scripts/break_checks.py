"""Deliberate breaks: each one changes a line of the app, runs the tests that
should catch it, and puts the line back. Every break must be CAUGHT.

Run from frontend/:  uv run python scripts/break_checks.py
The results are in docs/TEST-BREAKS.md. Never leaves a file changed: the
original text is written back even if pytest fails to start.
"""

import subprocess
import sys
from pathlib import Path

# (requirement, file, the original text, the broken text, the tests that must fail)
BREAKS: list[tuple[str, str, str, str, str]] = [
    (
        "E2.1 add",
        "views/add_book.py",
        "        books_changed()\n",
        "        pass  # BREAK\n",
        "tests/test_book_pages.py::test_add_book_saves_it_in_the_chosen_language_and_opens_its_card",
    ),
    (
        "E2.1 edit",
        "views/edit_book.py",
        "api.update_book(book.id, changes)",
        "api.update_book(book.id, {})",
        "tests/test_book_pages.py::test_edit_sends_only_the_changed_field",
    ),
    (
        "E2.1 delete",
        "views/edit_book.py",
        "                api.delete_book(book.id)\n",
        "                None  # BREAK\n",
        "tests/test_book_pages.py::test_delete_needs_confirmation",
    ),
    (
        "E2.2 empty",
        "views/library.py",
        "if not books:\n",
        "if False:\n",
        "tests/test_library_page.py::test_empty_library_says_what_to_do_first",
    ),
    (
        "E2.3 server down",
        "api.py",
        'raise BackendUnavailable(f"no connection: {exc}")',
        'raise ApiError(f"no connection: {exc}")',
        "tests/test_library_page.py::test_server_down_shows_a_next_step",
    ),
    (
        "E2.4 422 in words",
        "forms.py",
        'lines.append(f"**{field_label(error.field, lang)}:** {text}")',
        "lines.append(text)",
        "tests/test_book_pages.py::test_add_book_shows_422_in_words_and_keeps_the_values"
        " "
        "tests/test_book_pages.py::test_edit_shows_422_in_words",
    ),
    (
        "E2.5 lost reply",
        "api.py",
        'raise OutcomeUnknown(f"{method} {path}: reply lost: {exc!r}")',
        'raise BackendUnavailable(f"{method} {path}: reply lost: {exc!r}")',
        "tests/test_book_pages.py::test_lost_reply_says_may_have_been_saved_and_keeps_the_form",
    ),
    (
        "502 on save",
        "api.py",
        'raise OutcomeUnknown(f"{method} {path} returned {code}")',
        'raise ServerWaking(f"{method} {path} returned {code}")',
        "tests/test_book_pages.py::test_proxy_502_on_save_says_may_have_been_saved",
    ),
    (
        "X1 409",
        "api.py",
        "raise Conflict(detail(response))",
        "raise ApiError(detail(response))",
        "tests/test_book_pages.py::test_add_book_409_is_friendly "
        "tests/test_book_pages.py::test_edit_409_is_friendly",
    ),
    (
        "X1 500",
        "api.py",
        'raise ServerError(f"{method} {path} returned {code}")',
        'raise ApiError(f"{method} {path} returned {code}")',
        "tests/test_library_page.py::test_server_bug_500_has_its_own_message "
        "tests/test_book_pages.py::test_add_book_500_says_server_bug_and_keeps_the_form",
    ),
    (
        "X2 wrong shape",
        "api.py",
        'except ValidationError as exc:\n        raise BadResponse(f"not a book',
        'except KeyError as exc:\n        raise BadResponse(f"not a book',
        "tests/test_book_pages.py::test_add_book_reply_that_is_not_a_book_is_clear",
    ),
    (
        "X3 cache cleared",
        "books_data.py",
        "    load_books.clear()\n",
        "    pass  # BREAK\n",
        "tests/test_book_pages.py::test_add_book_saves_it_in_the_chosen_language_and_opens_its_card",
    ),
    (
        "no traceback",
        "books_data.py",
        '        key, icon = "error.bug", ":material/bug_report:"',
        "        raise exc",
        "tests/test_every_page.py",
    ),
    (
        "delete, server down",
        "views/edit_book.py",
        "            except api.ApiError as exc:",
        "            except api.NotFound as exc:",
        "tests/test_book_pages.py::test_delete_with_the_server_down_keeps_the_book",
    ),
    (
        "X11 analytics off",
        "analytics.py",
        "    if not key:\n        return None",
        "    if not key:\n        key = 'phc_x'",
        "tests/test_analytics.py::test_without_a_key_nothing_is_made_or_sent",
    ),
]


def main() -> int:
    missed = 0
    for name, file, old, new, tests in BREAKS:
        path = Path(file)
        original = path.read_text()
        if old not in original:
            print(f"{name}: the line to break is gone from {file}; update this script")
            missed += 1
            continue
        path.write_text(original.replace(old, new, 1))
        try:
            run = subprocess.run(
                ["uv", "run", "pytest", "-q", "-p", "no:cacheprovider", *tests.split()],
                capture_output=True,
                text=True,
            )
        finally:
            path.write_text(original)
        result = run.stdout.strip().splitlines()[-1]
        caught = run.returncode != 0
        missed += not caught
        print(f"{'CAUGHT    ' if caught else 'NOT CAUGHT'} {name} ({file}): {result}")
    return 1 if missed else 0


if __name__ == "__main__":
    sys.exit(main())
