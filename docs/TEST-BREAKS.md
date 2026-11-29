# Deliberate breaks: every test fails when its feature is broken (E2.6)

A test that passes even when the feature is broken proves nothing. So for each
requirement we break the code on purpose, run the tests that should catch it, and
put the code back.

Run it yourself, from `frontend/`:

```bash
uv run python scripts/break_checks.py
```

The script changes one line at a time, runs only the listed tests, and always writes
the original line back. It exits with an error if any break is **not** caught, or if
the line to break has moved (then the script needs updating).

## AppTest (task 9), 28 Nov 2026: 15 of 15 caught

| Requirement | What is broken | File | Tests that fail |
|---|---|---|---|
| E2.1 add | The library isn't told about the new book (cache not cleared) | `views/add_book.py` | `test_add_book_saves_it_in_the_chosen_language_and_opens_its_card` |
| E2.1 edit | Saving sends no changes | `views/edit_book.py` | `test_edit_sends_only_the_changed_field` |
| E2.1 delete | "Yes, delete" doesn't send the delete | `views/edit_book.py` | `test_delete_needs_confirmation` |
| E2.2 | The empty library shows no message | `views/library.py` | `test_empty_library_says_what_to_do_first` |
| E2.3 | Server down is treated as an unknown error | `api.py` | `test_server_down_shows_a_next_step` |
| E2.4 | A 422 loses the field name | `forms.py` | `test_add_book_shows_422_in_words_and_keeps_the_values`, `test_edit_shows_422_in_words` |
| E2.5 | A lost reply says "nothing was saved" | `api.py` | `test_lost_reply_says_may_have_been_saved_and_keeps_the_form` |
| E2.5 | A 502 on a save says "waking up" instead of "may have been saved" | `api.py` | `test_proxy_502_on_save_says_may_have_been_saved` |
| X1 409 | A conflict becomes an unknown error | `api.py` | `test_add_book_409_is_friendly`, `test_edit_409_is_friendly` |
| X1 500 | A server bug becomes an unknown error | `api.py` | `test_server_bug_500_has_its_own_message`, `test_add_book_500_says_server_bug_and_keeps_the_form` |
| X2 | A reply in the wrong shape is not checked | `api.py` | `test_add_book_reply_that_is_not_a_book_is_clear` |
| X3 | The book list cache isn't cleared after a change | `books_data.py` | `test_add_book_saves_it_in_the_chosen_language_and_opens_its_card` |
| No traceback | A 500 crashes the page instead of a message | `books_data.py` | `test_no_page_shows_a_traceback` (6 page cases) |
| Delete fails | A delete with the server down shows no message | `views/edit_book.py` | `test_delete_with_the_server_down_keeps_the_book` |
| X11 | Analytics sends without a key | `analytics.py` | `test_without_a_key_nothing_is_made_or_sent` |

## e2e in a browser (task 10): 3 of 3 caught

First run in PR #30; run again on 29 Nov 2026 on `main` after the one-library change
(PR #31) and the genre list (PR #32). Each failed test kept a Playwright trace
(`test-results/…/trace.zip`, with screenshots, the page and the network).

| Requirement | What is broken | File | Test that fails |
|---|---|---|---|
| E2.1 edit | Saving an edit drops the genre | `views/edit_book.py` | `test_add_edit_delete_survive_a_reload` |
| E2.1 delete | "Yes, delete" sends nothing | `views/edit_book.py` | `test_add_edit_delete_survive_a_reload` |
| The finish window | "I finished it" doesn't save | `quick.py` | `test_start_and_finish_windows_save` |

Earlier PRs ran their own breaks too (for example PR #19 for the waking server and
PR #25 and #26 for analytics); they are described in those PRs.
