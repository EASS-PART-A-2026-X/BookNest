# BookNest — Product specification

BookNest tracks a personal reading life: the books I finished, what I thought of
them, where I stand in each series, which authors I love, and what to read next.

This document is the source of truth for scope. Every course requirement is mapped
to the part of the product that satisfies it in [Requirement mapping](#requirement-mapping).
Course rules: [EASS Class X course guide](https://eass-part-a-2026-x.github.io/lecture-notes/).

## Users and core flows

One user (the owner of the library). No accounts or login in scope.

1. **Library:** add a book I started reading or already finished, give a finished book
   1–5 stars and a written review; edit or delete it. Start and finish dates show how
   long each book took to read.
2. **Series:** mark a book as part of a series with its position; see how far I am in each
   series, the next book, and books I have not read yet or that are not released yet.
3. **Favorite authors:** derived from my library — the more books I read by an author
   and the higher I rate them, the higher they rank.
4. **AI recommendations:** an AI agent reads my profile (authors, genres, ratings, reviews)
   and recommends real, published books I have not read, each with a reason.
5. **AI series suggestions:** for a series I track, the agent proposes missing books;
   I confirm each one before it is saved.

## Architecture

```
Browser ──> frontend (Streamlit, :8501) ──HTTP──> backend (FastAPI, :8000) ──HTTP──> ai-service (FastAPI + Pydantic AI, :8001)
                                                        │
                                                        └── SQLite on a Docker volume (backend only)
```

- The **backend** is the only service that reads or writes the database.
- **Deployed** (required by the instructor, 24 Nov): backend and frontend run as two
  free Render web services built from their Dockerfiles (`render.yaml`); the
  database is Neon's free Postgres, because a free Render disk is wiped on every
  restart. Locally, in tests and in Docker the database stays SQLite.
- The **frontend** calls only the backend; never the database or the ai-service.
- The **ai-service** is stateless: it returns candidates, the backend validates them
  before anything is saved. Its port is not published outside Compose.
- Repository layout: `backend/`, `frontend/`, `ai-service/`, each with its own
  `pyproject.toml`, `uv.lock`, `Dockerfile` and `tests/`; `compose.yaml` at the root.

## Data model

### Book (stored)

| Field | Type | Rules |
|---|---|---|
| `id` | int | Assigned by the backend |
| `title` | str | Required, 1–200 chars, trimmed |
| `author` | str | Required, 1–120 chars, trimmed |
| `genre` | str \| null | 1–50 chars. The site saves a code from its list (`fantasy`, `science_fiction`, …, `other`, in `frontend/genres.py`) and shows it in the site's language; older free text is kept |
| `status` | enum | `reading`, `finished`, `want_to_read`, `unreleased`; default `finished` |
| `rating` | int \| null | 1–5; allowed only when `status = finished` |
| `review` | str \| null | Up to 5,000 chars; allowed only when `status = finished` |
| `started_at` | date \| null | Allowed only when `status` is `reading` or `finished`; not in the future |
| `finished_at` | date \| null | Allowed only when `status = finished`; not in the future; not before `started_at` |
| `series_name` | str \| null | 1–120 chars |
| `series_position` | int \| null | 1–100; requires `series_name` |
| `language` | enum | `en` or `he`, default `en`: the language the book was added in. The site shows every book in both languages |
| `cover_url` | str \| null | An `http(s)` link to the cover image, up to 500 chars. When a book is added without one, the backend looks it up in Open Library by title and author; nothing found still saves the book |
| `created_at`, `updated_at` | datetime | Set by the backend |

Domain rules:

- **Reading dates are set automatically, and can be overridden:**
  - a new `reading` book, or a book changed to `reading`, with no `started_at` → today;
  - a book changed to `finished` with no `finished_at` → today;
  - a new `finished` book gets no date: it is usually a past read, and today would be wrong;
  - a date sent explicitly wins, so books read in the past can be entered with their real dates;
  - `started_at` stays optional for `finished` books, because old reads often have no known start.
- **PATCH** sends only the fields that change. `null` on an optional field clears it
  (for example `"review": null`); `null` on `title`, `author` or `status` → `422`.
  The update is merged into the stored book and every rule runs on the result; on failure
  the book is unchanged. Rating and review can be edited any time while the book is `finished`.
- `reading_days` (public output only, not stored): `finished_at − started_at + 1` when both
  dates exist, otherwise `null`. A book started and finished on the same day took 1 day.
- The same `(series_name, series_position)` pair cannot appear twice, in any language → `409 Conflict`.
  Series are grouped by name only (any letter case), so books in both languages share one series.
- Separate Pydantic models for create, update (partial) and public output, all with
  `extra="forbid"`; violations → `422`.
- Author and series names are compared case-insensitively and trimmed, so
  "Brandon Sanderson" and "brandon sanderson " are one author.

### Series view (derived, not stored)

Computed from books that share a `series_name`, compared case-insensitively. The series is
shown under the name of its lowest-position book; books are in position order, books without
a position last.

- `read_count` / `known_count` — e.g. "3 of 5".
- `next_to_read` — the `reading` book (the current one); else the lowest-position
  `want_to_read` book; else none. An `unreleased` book is never next: it cannot be read yet.
- `missing` — known books with status `want_to_read`; `upcoming` — status `unreleased`.
- `missing_positions` — positions below the highest known one that have no book
  (books 1 and 3 known → `[2]`).
- `GET /series` returns the summary of every series (counts, next book, gaps);
  `GET /series/{name}` adds the full `books`, `missing` and `upcoming` lists.

### Favorite authors (derived, not stored)

For each author with at least one `finished` book (names compared case-insensitively,
shown as in the first book added): `rank`, `books_read`, `average_rating` (rated books
only, rounded to one decimal; `null` when none is rated) and `rated_count`. Authors are
ranked by `books_read`, then `average_rating` (no average last), then name. An author is a
**favorite** when at least 2 books are rated (`rated_count >= 2`) and the exact (unrounded)
`average_rating >= 4`; one 5-star book plus an unrated one is not enough. The
rule lives in one tested function, `is_favorite` in `backend/app/authors.py`.

### Recommendation (stored)

`id`, `title`, `author`, `reason`, `created_at`, `model` (name or `test`).
Saved by the backend only after validation.

## API

### Backend (port 8000)

| Method | Path | Purpose | Success | Errors |
|---|---|---|---|---|
| GET | `/health` | Liveness | 200 | — |
| POST | `/books` | Create | 201 | 409, 422 |
| GET | `/books` | List (filter: `status`, `author`, `series_name`, `language`) | 200 | 422 |
| GET | `/books/{id}` | Read | 200 | 404 |
| PATCH | `/books/{id}` | Partial update | 200 | 404, 409, 422 |
| DELETE | `/books/{id}` | Delete | 204 | 404 |
| POST | `/books/{id}/find-cover` | Look for the cover again (Google Books, then Open Library); keep it if found | 200 | 404 |
| POST | `/books/find-covers` | Look for a cover for every book without one; reply `{"checked", "found"}` | 200 | |
| GET | `/covers?q=` | Covers to choose from for any search, each with its book's title and author; saves nothing | 200 | 422 |
| GET | `/series` | All series with progress | 200 | — |
| GET | `/series/{name}` | One series in position order | 200 | 404 |
| GET | `/authors` | Authors ranked, with `is_favorite` | 200 | — |
| POST | `/recommendations` | Ask the ai-service, validate, save | 201 | 502, 503, 504 |
| GET | `/recommendations` | Saved recommendations | 200 | — |
| POST | `/series/{name}/suggestions` | Ask the ai-service for missing books (not saved) | 200 | 404, 502, 503, 504 |

A suggestion is accepted by the user through the ordinary `POST /books`.

### AI service (port 8001, internal)

| Method | Path | Input | Output |
|---|---|---|---|
| GET | `/health` | — | `{"status": "ok"}` |
| POST | `/recommend` | Reading profile: favorite authors, genres, rated books with reviews, titles already known | List of `{title, author, reason}` |
| POST | `/series/suggest` | Series name and the books known in it | List of `{title, position, status}` |

The contract is frozen in a committed OpenAPI snapshot and checked by a contract test.

## AI design (Pydantic AI)

- An agent with an `output_type`, `instructions`, a deps-backed tool (the reading profile)
  and a plain tool.
- **Real books, not invented ones:** a lookup tool checks candidates against Open Library.
  An output validator rejects (with `ModelRetry`) a book that is already in the library,
  a duplicate, or an empty reason.
- The backend validates the result again before saving (defense in depth).
- Tests use `TestModel` / `FunctionModel` with `ALLOW_MODEL_REQUESTS = False`; no key and
  no network. Real runs use a free local model (Ollama) or an API key from `.env`,
  documented separately.

## Failure behavior

| Situation | Backend | User sees |
|---|---|---|
| ai-service down / refused / timeout | 503 within a few seconds | "Recommendations are unavailable right now; your library still works." |
| ai-service returns 4xx or a malformed body | 502 | Same friendly message, no traceback |
| Model rate limit / provider error | ai-service maps to 429 / 502 / 504 | Friendly message |
| Invalid input | 422, zero calls to the ai-service | The field name in words |
| Backend down | — | A next step in the UI; recovers after restart and reload |
| Lost reply after a write | — | "Your change may have been saved; refresh to check." |

Retries live in one layer only (backend → ai-service): at most 3 attempts with backoff
for timeouts, connect errors, 503 and 504; one try for everything else.

## Frontend (Streamlit)

Pages: **Library** (list, add, edit, delete, filter), **Series**, **Authors**,
**Recommendations**. Every screen has loading, empty, error and success states. One
module owns all HTTP calls to the backend; no database access.

## Delivery plan

| Milestone | Due | Scope |
|---|---|---|
| EX1 | Mon 9 Nov 2026 | Backend: Book CRUD with validation, SQLite persistence and idempotent seed, tests, Dockerfile (non-root user, volume), README run/test instructions |
| EX2 | Mon 30 Nov 2026 | Backend series and authors views; Streamlit frontend with all states; automated UI/integration tests |
| EX3 | Mon 11 Jan 2027 | ai-service, contract test, Compose, failure tests, retries, evals, CI, runbook, `v1.0.0` tag, live demo, English-narrated video |
| Open source | Mon 11 Jan 2027 | Three merged PRs in qualifying repositories, seven-field evidence table |

## Requirement mapping

Status: ☐ planned · ◐ in progress · ☑ done and verified.

### Product (all assignments)

| # | Requirement | Where BookNest meets it | Status |
|---|---|---|---|
| P1 | One narrow domain grown through EX1–EX3 | Personal reading tracker | ☐ |
| P2 | Backend: FastAPI, Pydantic validation, domain logic, persistence, tests, calls the third service | `backend/` — series and author rules, SQLite, calls to ai-service | ☐ |
| P3 | Browser frontend through the backend API only; loading, empty, error states | `frontend/` Streamlit; `api.py` is the only module that calls the backend; E2.2, E2.3 | ☑ |
| P4 | Independent third service with Pydantic AI and a clear contract, called over HTTP | `ai-service/` recommendations and series suggestions | ☐ |
| P5 | Only the backend touches storage | frontend has no DB code (E2.7); ai-service stateless (EX3) | ◐ |
| P6 | Data survives the documented restart | Docker volume for SQLite; restart test | ☑ |
| P7 | Input validation, secret management, permissions | `extra="forbid"`, field limits, `.env` ignored, non-root containers | ☐ |
| P8 | Repository in the EASS-PART-A-2026-X organization; graders can clone | `EASS-PART-A-2026-X/BookNest` (private: confirm grader access) | ◐ |

### EX1 — Backend

| # | Requirement | Evidence | Status |
|---|---|---|---|
| E1.1 | Five CRUD routes plus `/health`, correct status codes | `tests/test_books.py` (201, 200, 204, 404, 409, 422); PR #4 | ☑ |
| E1.2 | Separate Create / Update / Public models, `extra="forbid"`, a limit on every field | `backend/app/schemas.py`, `tests/test_schemas.py`; PR #3 | ☑ |
| E1.3 | Tests assert status codes **and** bodies, fresh store per test, at least 8 | `66 passed`; in-memory DB per test; each rule broken on purpose in its PR | ☑ |
| E1.4 | Persistence with `DATABASE_URL`; idempotent, validated seed; restart test | `test_restart.py`, `test_seed.py`; volume check in PR #8; PRs #5, #7 | ☑ |
| E1.5 | Dockerfile; container runs as a non-root user (uid 10001) | `uid=10001(appuser)`; checked in CI; PR #8 | ☑ |
| E1.6 | `ruff check` and `ruff format --check` pass | Local and CI on every PR | ☑ |
| E1.7 | No `.db` file or `data/` in Git | `git check-ignore -v backend/data/booknest.db` → `.gitignore` rule | ☑ |
| E1.8 | README: setup, run, test (local and Docker), `DATABASE_URL` documented | README, `.env.example`; followed from a clean clone | ☑ |

### EX2 — Frontend plus backend

| # | Requirement | Evidence | Status |
|---|---|---|---|
| E2.1 | Create, edit, delete through the UI; state persists in the backend after reload | e2e `test_add_edit_delete_survive_a_reload` (add → reload → edit → reload → delete → reload) and `test_start_and_finish_windows_save`; backend log `POST 201`, `PATCH 200`, `DELETE 204`; checked on the live site; PRs #18, #24, #30 | ☑ |
| E2.2 | Every list has an empty state that says what to do first | `test_empty_library_says_what_to_do_first`, `test_empty_tab_points_to_adding_a_book`, `test_no_series_says_what_to_do`, `test_no_finished_books_says_what_to_do` | ☑ |
| E2.3 | Backend stopped → a next step, no traceback; recovers after restart | `test_server_down_shows_a_next_step`, `test_refresh_after_the_server_is_back_shows_the_books`, `test_sleeping_server_says_it_is_waking_up`, `test_no_page_shows_a_traceback` (every page × 4 failures); README manual checks; live incident and fix in [INCIDENTS.md](INCIDENTS.md); PRs #19, #20, #29 | ☑ |
| E2.4 | 422 shown in words naming the field | `test_add_book_shows_422_in_words_and_keeps_the_values`, `test_edit_shows_422_in_words` | ☑ |
| E2.5 | Lost reply after a write says the outcome is unknown | `test_lost_reply_says_may_have_been_saved_and_keeps_the_form`, `test_proxy_502_on_save_says_may_have_been_saved`; a save is never retried | ☑ |
| E2.6 | One automated UI or integration flow; each test fails when its rule breaks | AppTest in `frontend/tests/`, Playwright in `frontend/e2e/` (traces kept on failure, run in CI); `scripts/break_checks.py` and the e2e breaks: every break caught ([TEST-BREAKS.md](TEST-BREAKS.md)); PRs #29, #30 | ☑ |
| E2.7 | No database code in the frontend | `grep -nE 'httpx\|sqlmodel\|sqlite\|st\.connection' streamlit_app.py views/*.py` prints nothing; a CI step on every PR | ☑ |
| E2.8 | README "Test the frontend" with exact commands; reproducible run instructions | README sections "Run locally", "Test" and "Test the frontend", followed from a clean clone | ☑ |
| E2.9 | Free deployment, working end to end | <https://booknest-web-s36g.onrender.com> (Render + Neon), README "Deployment" | ☑ |
| E2.10 | PostHog: real events from the live site | `frontend/analytics.py` (off without a key, no personal data); events from the live site: [images/posthog-activity.png](images/posthog-activity.png); PRs #25, #26 | ☑ |

### EX3 — Complete product

| # | Requirement | Evidence | Status |
|---|---|---|---|
| E3.1 | Agent: `output_type`, `instructions`, deps-backed tool, plain tool, output validator | `ai-service/app/agent.py` | ☐ |
| E3.2 | ai-service tests pass with no key and no network (`ALLOW_MODEL_REQUESTS = False`) | `uv run pytest` | ☐ |
| E3.3 | Backend tests: success, 503 (refused, timeout, 5xx), 502 (4xx, broken body), 422 with zero calls | Test names | ☐ |
| E3.4 | Contract test against a committed OpenAPI snapshot | `test_contract.py`; regeneration command in README | ☐ |
| E3.5 | Retries in one layer, max 3 with backoff; tested | Test names | ☐ |
| E3.6 | Docker Compose: clean clone, no `.env`, three healthy services with `up --build --wait` | Command output | ☐ |
| E3.7 | ai-service port not published; data survives `down`/`up`; `down -v` resets to seed | `curl` error; two lists | ☐ |
| E3.8 | `.env.example` lists every setting; `.env` ignored | `git check-ignore -v .env` | ☐ |
| E3.9 | Evaluation: 8–10 cases, 3+ evaluators, dated results naming model and configuration | `evals/` + README table | ☐ |
| E3.10 | CI runs every service's tests and a Compose smoke test, green on the tagged commit | `gh run list --commit` (backend tests + Docker build in CI since PR #6) | ◐ |
| E3.11 | Runbook: setup, run, test, troubleshooting, restart vs reset vs restore | README | ☐ |
| E3.12 | Real-model instructions separate and optional | README | ☐ |
| E3.13 | Release tag `v1.0.0` | `git tag` | ☐ |
| E3.14 | English-narrated video (~5 min): architecture, workflow + persistence, AI call, fault + recovery, tag + CI + eval + limitation; link in README | Video link, tested signed out | ☐ |
| E3.15 | Live demo and individual technical discussion | Rehearsal | ☐ |
| E3.16 | AI-use note: tools, help received, checks performed | README | ◐ |

### Open source

| # | Requirement | Evidence | Status |
|---|---|---|---|
| O1 | Three merged PRs in repositories with >10,000 stars, open-source license, not forks | apache/airflow#76562, python-poetry/poetry#11212 and #11210; `gh pr view` / `gh repo view` (30 Nov 2026) | ☑ |
| O2 | Merged into the main development branch | all three merged into `main`; `gh api …/compare` → `ahead` | ☑ |
| O3 | Seven-field evidence table in the README | README "Open-source contributions" | ☑ |
| O4 | All maintainer-facing text written by me; CONTRIBUTING and AI policy read first | Confirmed by Ron for PRs apache/airflow#76562, python-poetry/poetry#11212 and #11210 | ☑ |

## Quality bar (beyond the minimum)

- Every test is checked by breaking the rule it protects at least once.
- CI from EX1 onward (lint + tests), not only at the end.
- Small pull requests inside BookNest, one per step, each with its evidence in the description.
- Out of scope: accounts and login, multiple users, cloud hosting, Kubernetes, Redis.
