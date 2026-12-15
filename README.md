# BookNest

A personal reading tracker: keep a library of the books you read with star ratings
and reviews, follow your progress through each series, see which authors you love most,
and get AI recommendations for real books you have not read yet.

Built for the EASS course (HIT, Class X, 2026–2027) with FastAPI, Pydantic,
Pydantic AI and Docker.

> **Status:** EX1 (backend) and EX2 (website) complete. The API keeps the books, series
> and favorite authors; the Streamlit site, in Hebrew and English, shows one library with
> covers, a reading journal for each book, series and reading statistics, and lets you
> add, edit and delete books. It is live for free on Render with a Neon Postgres database
> (see [Deployment](#deployment)), counts its use with PostHog, and is tested down to a
> real browser (see [Test the frontend](#test-the-frontend)). The AI service (EX3) comes next.
> Full scope, API and requirement checklist: [docs/SPEC.md](docs/SPEC.md).

## Features

- **Library:** add, edit and delete books; mark a book as reading or finished, with
  start and finish dates that show how long it took; rate it 1–5 stars and write a review.
- **Series tracking** _(EX2)_: see where you are in each series, the next book, books you
  have not read yet and books not released yet.
- **Favorite authors** _(EX2)_: ranked automatically from the books you read and how you rated them.
- **Website** _(EX2)_: a home page with a wooden bookcase of the books you read (each
  author in a corner of their own, each series in order), all books with search, each book's card as a page of a reading journal, quick "I started a new
  book" and "I finished it" windows, series, and the story of your reading in numbers.
  Hebrew (right to left) or English; covers from Google Books and Open Library.
- **AI recommendations** _(EX3)_: an agent suggests real, published books based on your authors,
  genres, ratings and reviews, each with a reason.
- **AI series suggestions** _(EX3)_: the agent proposes missing books in a series; you confirm
  before anything is saved.

## Architecture

```
Browser ──> frontend (Streamlit, :8501) ──> backend (FastAPI, :8000) ──> ai-service (Pydantic AI, :8001)
                                                   │
                                                   └── SQLite (owned by the backend only)
```

The frontend talks only to the backend. Only the backend reads and writes the database.
The ai-service returns candidates; the backend validates them before saving.
The ai-service does not exist yet. Deployed, the database is Postgres (Neon) instead of
SQLite; see [Deployment](#deployment).

## Prerequisites

| Tool | Version used | Check |
|---|---|---|
| [uv](https://docs.astral.sh/uv/) | 0.13.7 | `uv --version` |
| [Docker](https://docs.docker.com/get-docker/) | 29.9 | `docker --version` |

uv installs Python 3.14 by itself (pinned in `backend/.python-version`). No accounts, keys or
paid services are needed.

## Quick start (Docker)

From the repository root:

```bash
cp .env.example .env
docker build -t booknest-backend backend
docker run -d --name backend -p 127.0.0.1:8000:8000 \
  -v booknest-data:/app/data --env-file .env booknest-backend
curl -sS --retry 10 --retry-all-errors --retry-delay 1 localhost:8000/health
```

Expected: `{"status":"ok"}` (one or two `curl: (52)` lines while the server starts are normal).
Open <http://localhost:8000/docs> to try every route in the browser; with
`SEED_DEMO_DATA=1` an empty library starts with six demo books, three in English and three in Hebrew.

Stop and remove the container (the data stays in the `booknest-data` volume):

```bash
docker rm -f backend
```

If `docker run` fails because the port is taken, something else (often `fastapi dev`) is
already listening on port 8000: stop it first.

## Run locally (without Docker)

```bash
cd backend
uv sync
SEED_DEMO_DATA=1 uv run fastapi dev
```

The server reloads on every code change. Without `SEED_DEMO_DATA=1` the library starts empty.
Data is stored in `backend/data/booknest.db`. Stop with **Ctrl+C**.

### Frontend

With the backend running on port 8000, in a second terminal:

```bash
cd frontend
uv sync
uv run streamlit run streamlit_app.py
```

Open <http://localhost:8501>. The home page shows the books you read on a bookcase of
three shelves (a long shelf turns with arrows), then your numbers and the books you are
reading or want to read; **All books** lists every book, with a search box (title, author or series) and status
buttons; a cover opens the book's card. To point the frontend at another backend, set
`BACKEND_URL` (for example `BACKEND_URL=http://localhost:9000 uv run streamlit run streamlit_app.py`).
If the backend is stopped or asleep, the page first waits for it (up to about 75 s, trying
again after short pauses), then says what happened and offers **Refresh**; nothing crashes.

**Add, edit, delete.** **Add a book** shows only the fields that fit the chosen status
(a rating only for a finished book, for example) and saves the book with the language it was added in.
At its top an empty spot waits for the cover: **Find a cover** searches the title and author
typed so far and shows the cover that looks right, with **Use this cover** and **Other covers**;
the chosen cover fills the spot at once and is saved with the book. With none chosen, the
backend looks for one by itself.
**Edit the book** on a book's card turns the card into the whole form (title, author,
cover and the rest); only the changed fields are sent (PATCH). There is no separate edit page.
**Delete** asks first ("This can't be undone") and deletes only after **Yes, delete**.
When a save fails, the form keeps what was typed and says why, in words:

| Backend answer | What the page shows |
|---|---|
| 422 | every problem with its field name, e.g. "**Rating:** must be at most 5" |
| 409 | "Number 1 in 'Mistborn' already belongs to another book. Choose another number…" |
| 404 | "This book is gone. It may have been deleted in another window…" |
| no connection | "No reply from …, so nothing was saved. What you typed is still here…" |
| sent, but the reply was lost (timeout, 502/503/504) | "**This may have been saved.** … Before trying again, open the Library and check, so you don't save it twice." |
| 500 | "The server hit an error … if it keeps happening, it is a bug" |

A save is sent **once**, never retried by the page, so a lost reply can't create the same
book twice. Reading the list is retried while the server wakes:

| While loading the list | What the page shows |
|---|---|
| 502/503/504 (Render's proxy while our server is not up) | a spinner, then the books; after ~75 s: "The server is still waking up… press Refresh" |
| no connection at all | "Can't reach the BookNest server…" |
| 500 | "The server hit an error…" |
| a reply in a shape the page can't use | "Something went wrong on the server…" |

Every odd reply is written to the frontend log (method, path, status, Render's
`x-render-*` headers and the first 200 characters of the body; never the request body),
so on Render you can see in **booknest-web → Logs** what the backend's address answered.

**Hebrew and English.** The site opens in Hebrew, right to left. The **עברית | English**
button at the top switches the words on the screen only: there is one library, and
every book shows in both languages, with its title and review as they were written. The choice
is kept in the address (`?lang=English`), so a reload or a shared link keeps it.
Every text lives in `frontend/i18n.py`; to add one, add a key with both languages
(`tests/test_i18n.py` fails if a language is missing).

## Test

From `backend/`, and the same four commands from `frontend/`:

```bash
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run mypy .
```

Expected: `166 passed`, `All checks passed!`, `… files already formatted`,
`Success: no issues found` (frontend: `759 passed`; the numbers grow as tests are added). ruff is the linter and formatter; mypy
checks types (strict for the code, lighter for tests). The backend tests need no
network and no running server: each test gets its own in-memory database, and the
restart and seed tests use a temporary file. The frontend tests need no server either:
`api.py` talks to a fake backend (httpx `MockTransport`), and the pages run in-process with
Streamlit's `AppTest`. The pages contain no HTTP or database code — this prints nothing:

```bash
cd frontend && grep -nE 'httpx|sqlmodel|sqlite|st\.connection' streamlit_app.py views/*.py
```

To run the backend tests on Postgres too, as CI does, start a throwaway database
(Docker) and point the tests at it:

```bash
docker run -d --rm --name booknest-pg-test -e POSTGRES_PASSWORD=test \
  -e POSTGRES_DB=booknest_test -p 127.0.0.1:55432:5432 postgres:17-alpine
TEST_DATABASE_URL=postgresql://postgres:test@127.0.0.1:55432/booknest_test uv run pytest
docker rm -f booknest-pg-test
```

CI runs on every pull request ([.github/workflows/ci.yml](.github/workflows/ci.yml)):
the four commands for both services, the backend tests on Postgres, the grep check, the
e2e tests in a browser, a Docker build of both images (each must run as a non-root user),
and a check of `render.yaml`.

## Test the frontend

From `frontend/`. Three kinds of tests, from fast to real:

**1. Unit and page tests** (no server, no browser, under a minute):

```bash
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run mypy .
grep -nE 'httpx|sqlmodel|sqlite|st\.connection' streamlit_app.py views/*.py
```

Expected: `759 passed`, `All checks passed!`, `… files already formatted`,
`Success: no issues found`, and nothing from `grep` (the pages have no HTTP or database
code). `api.py` talks to a fake backend (httpx `MockTransport`) and every page runs in
Streamlit's `AppTest`: the empty states, a 422 in words, a 409, a 404, a 500, a reply in the
wrong shape, the server down or asleep, a reply lost after a save, both languages, and
`tests/test_every_page.py`, which opens every page with every kind of failure and checks
that none shows a traceback.

**2. End to end, in a real browser** (Playwright, under a minute):

```bash
uv run playwright install chromium
uv run pytest e2e
```

Expected: `3 passed`. The tests start the real backend (with an empty SQLite file in a
temporary folder, and no cover lookups) and the real Streamlit site on free ports, and drive
Chromium: add a book, reload, edit it, reload, delete it, reload; save from the "I started a
new book" and "I finished it" windows; a Hebrew book shows in both languages. They never
touch the live site. A failed test keeps a Playwright trace in `test-results/`; open it with
`uv run playwright show-trace test-results/<test>/trace.zip` (in CI it is uploaded as the
`playwright-traces` artifact).

**3. Deliberate breaks** (each test must fail when its feature breaks):

```bash
uv run python scripts/break_checks.py
```

Expected: every line starts with `CAUGHT`. The script breaks one line of the app per
requirement, runs the tests that should notice, and always puts the line back. The results,
and the e2e breaks, are in [docs/TEST-BREAKS.md](docs/TEST-BREAKS.md).

## Configuration

Every setting is listed in [.env.example](.env.example). `.env` is git-ignored.

| Variable | Default | Meaning |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./data/booknest.db` | Where the SQLite database lives, relative to the working directory (`backend/` locally, `/app` in Docker, which is the volume mount) |
| `SEED_DEMO_DATA` | unset (no demo data) | `1` inserts six demo books on startup, **only into an empty library** (no book in any language). Off by default so demo books never mix into a real library |
| `BACKEND_URL` | `http://localhost:8000` | Frontend only: where the Streamlit app finds the backend API |
| `COVER_LOOKUP` | `1` | Backend only: `0` stops looking up covers when a book is added (tests never reach Google or Open Library either way) |
| `GOOGLE_BOOKS_API_KEY` | unset | Backend only: covers are looked up in Google Books first (it has many Hebrew editions), then Open Library. Unset: Open Library only. A secret: set it in Render's Environment tab, never in the code |
| `PORT` | `8000` (backend), `8501` (frontend) | The port each Docker image listens on; Render sets it |
| `POSTHOG_API_KEY` | unset (analytics off) | Frontend only: the PostHog project key (`phc_…`). Without it nothing is sent, which is how tests and CI run |
| `POSTHOG_HOST` | `https://us.i.posthog.com` | Frontend only: PostHog's US cloud, where the project lives. It must match the project's region, or events are rejected |

`DATABASE_URL` also accepts a Postgres URL (`postgresql://…`), which is how the deployed
site stores its data.

## Analytics

The live site counts how BookNest is used with [PostHog](https://posthog.com), from the
Streamlit server (`frontend/analytics.py`). No JavaScript and no cookies.
Events from the live site in PostHog → Activity, 29 Nov 2026 (each from `posthog-python`,
the visitor a random id):

![PostHog Activity: page_viewed, book_finished and book_updated from the live site](docs/images/posthog-activity.png)

- **Off without a key.** No `POSTHOG_API_KEY` means no PostHog client and no network
  call. Tests remove the key, so they never send anything.
- **No personal data.** Only an event name and the properties below. Each event has a
  closed list of allowed properties; anything else, like a book title, is dropped
  before sending. No titles, authors, reviews or field values.
- **Anonymous.** The visitor is a random id per browser session. GeoIP is off, and the
  data is stored in PostHog's US cloud.
- **Never in the way.** If PostHog fails, the page carries on; the failure is only logged.

| Event | When | Properties |
|---|---|---|
| `page_viewed` | Moving to a page (once, not on every click) | `page`, `lang` |
| `shelf_turned` | An arrow on a home page bookcase shelf | `direction` (`next` / `back`) |
| `book_added` | A new book is saved | `source` (`form` / `quick`), `status`, `lang` |
| `book_started` | "Start reading" on a wanted book | `lang` |
| `book_finished` | "I finished it" is saved | `rating`, `first_time`, `lang` |
| `book_updated` | An edit is saved | `fields` (names of the changed fields only), `lang` |
| `book_deleted` | A book is deleted | `lang` |
| `error_shown` | Any error message | `kind` (e.g. `unavailable`, `waking`, `invalid`), `page` |

## Deployment

**Live site:** <https://booknest-web-s36g.onrender.com> (free plan: the first visit after a
quiet spell takes up to a minute).

| Part | Where | Free plan |
|---|---|---|
| Frontend `booknest-web` | Render web service, built from `frontend/Dockerfile` | sleeps after 15 min without visits |
| Backend `booknest-api` | Render web service, built from `backend/Dockerfile` | sleeps after 15 min; health check `/health` |
| Database | Neon Postgres (AWS Frankfurt) | 1 GB, sleeps after 5 min without queries |

- **How it is set up:** everything is in [render.yaml](render.yaml), a Render Blueprint.
  In Render: **New → Blueprint**, pick this repository, and paste two values when asked:
  `DATABASE_URL` (the Neon connection string) and `BACKEND_URL` (the API's public URL).
  Render may add a suffix to a service's address when the name is taken (ours became
  `booknest-web-s36g`), so copy the API's exact URL from its Render page; if
  `BACKEND_URL` is wrong, the Library page says it cannot reach the server.
  Secrets live only in the Render dashboard.
- **How a new version goes live:** merge a pull request to `main`. Render rebuilds a
  service when its folder changed, and only after CI passes (`autoDeployTrigger: checksPass`).
- **Asleep:** after 15 minutes without visits each service sleeps, and the first visit
  wakes it (up to a minute). Only a request from outside Render wakes the API: the
  site's own requests (inside Render) get a 502 and don't. So every page has the
  visitor's browser load `BACKEND_URL/health` once, which wakes it in about 20 s, while
  the site keeps asking for up to 75 s before it shows "still waking up". Before a
  demo, open the site a minute early. We don't keep the services awake with a timer:
  Render asks free users not to, and two services awake all month would need about
  1,488 hours, more than the 750 free ones.
- **Incidents:** every problem on the live site is recorded in
  [docs/INCIDENTS.md](docs/INCIDENTS.md), with what was seen, the cause and the fix.
- **Why Neon:** a free Render service has no lasting disk, so SQLite would lose every
  book on each restart. With Neon the data outlives every deploy and every sleep.
  Demo books are added only while the library is empty, and
  the `language` column is added to an older table on start, so no manual step is needed.

## API

Base URL `http://localhost:8000`. Interactive docs at `/docs`.

| Method | Path | Success | Errors |
|---|---|---|---|
| GET | `/health` | 200 `{"status":"ok"}` | — |
| POST | `/books` | 201, the book with its `id` | 409 series position taken, 422 invalid input |
| GET | `/books` | 200, list (filters: `status`, `author`, `series_name`, `language`; paging: `offset`, `limit` ≤ 100) | 422 |
| GET | `/books/{id}` | 200 | 404 |
| PATCH | `/books/{id}` | 200, the updated book | 404, 409, 422 |
| DELETE | `/books/{id}` | 204, no body | 404 |
| POST | `/books/{id}/find-cover` | 200, the book (its `cover_url` unchanged when nothing was found) | 404 |
| POST | `/books/find-covers` | 200, `{"checked": n, "found": m}`: looks for a cover for every book without one | |
| GET | `/covers?q=` | 200, up to 12 covers from Google Books and Open Library, each with its book's title and author (the book card's "Change cover"); saves nothing | 422 |
| GET | `/series` | 200, every series with its progress, sorted by name (filter: `language`) | 422 |
| GET | `/series/{name}` | 200, one series with its books in position order (any letter case; filter: `language`) | 404, 422 |
| GET | `/authors` | 200, authors with a finished book, ranked, with `is_favorite` (filter: `language`) | 422 |

Rules the API enforces (details in [docs/SPEC.md](docs/SPEC.md#data-model)):

- Status is one of `reading`, `finished`, `want_to_read`, `unreleased`.
- Rating (1–5), review and finish date only for `finished` books; start date only for
  `reading` or `finished` books; dates not in the future; finish not before start.
- Two books cannot hold the same position in the same series (case-insensitive) → 409.
- A new `reading` book starts today; a book changed to `finished` finishes today, unless dates are sent.
- PATCH sends only what changes; `null` clears an optional field such as a review.
  Every rule is checked on the merged book; if it fails, the book is unchanged.
- Unknown fields are rejected (422).
- **Series** are computed from the books, never stored. Books whose `series_name` differs only
  in letter case form one series. `next_to_read` is the book being read, else the lowest
  `want_to_read` book; an `unreleased` book is never next. `missing_positions` lists gaps,
  e.g. books 1 and 3 known → `[2]`.
- **Favorite authors** are computed from finished books: ranked by books read, then average
  rating (rated books only), then name. A favorite has ≥ 2 rated books and average ≥ 4.

## Data and persistence

| Where | Database file | Survives |
|---|---|---|
| Local | `backend/data/booknest.db` | server restarts |
| Docker | `/app/data/booknest.db` in the `booknest-data` volume | `docker rm -f backend` and a new `docker run` with the same `-v` |

The backend is the only process that opens the database. Tables are created on startup.
Database files are git-ignored and never copied into the image.

Reset to an empty library — **this deletes all data** (a volume is not a backup):

```bash
docker rm -f backend
docker volume rm booknest-data
```

## Manual checks

With the server running (Docker or local, on port 8000):

| Check | Command | Expected |
|---|---|---|
| Invalid input | `curl -s --json '{"title":"","author":"A","rating":9}' localhost:8000/books` | 422; errors at `body.title` and `body.rating` |
| Cross-field rule | `curl -s --json '{"title":"T","author":"A","status":"reading","rating":5}' localhost:8000/books` | 422 `rating is allowed only for finished books` |
| Missing book | `curl -s localhost:8000/books/999` | 404 `{"detail":"Book not found"}` |
| Series conflict | create two books with the same `series_name` and `series_position` | the second gets 409 |
| Persistence | create a book, `docker rm -f backend`, `docker run …` again, `curl localhost:8000/books` | the book is still there; demo books are not doubled |
| Non-root | `docker exec backend id` | `uid=10001(appuser) …` |

And the website, with both servers running locally (backend on 8000, site on 8501):

| Check | What to do | Expected |
|---|---|---|
| Add, edit, delete persist | **Add a book**, then reload; edit it on its card (**Edit the book**), reload; delete it, reload | each change is still there after the reload; the backend log shows `POST /books 201`, `PATCH 200`, `DELETE 204` |
| Server stopped | stop the backend (**Ctrl+C**), then press **Refresh** on **All books** | a spinner while it tries again (about 75 s), then "Can't reach the BookNest server" with what to do; no traceback |
| Server back | start the backend again, press **Refresh** | the books are back, no error |
| Lost reply | (covered by `test_lost_reply_says_may_have_been_saved_and_keeps_the_form`) | "This may have been saved" and the form keeps what was typed |
| Languages | press **English**, then **עברית** | only the words change; every book shows in both, as it was typed |

## Project structure

```
.env.example           every setting, no secrets
render.yaml            Render Blueprint: the two deployed services
.github/workflows/     CI on every PR: lint, format, types, tests (backend also on Postgres),
                       the no-database grep, e2e in a browser, Docker builds, render.yaml check
backend/
  app/main.py          routes, date rules, series check, startup
  app/series.py        the series view: progress, next book, gaps
  app/authors.py       the authors view: ranking and the favorite rule
  app/covers.py        cover lookups in Google Books and Open Library
  app/schemas.py       Pydantic models: every validation rule
  app/models.py        the database table
  app/db.py            DATABASE_URL, engine, session
  app/seed.py          demo books (validated, idempotent)
  tests/               API, series, authors, covers, schema, restart and seed tests
  Dockerfile           Python 3.14 + uv, non-root user, /app/data volume
frontend/
  streamlit_app.py     page setup, the language button, the menu and navigation
  views/               the pages: home.py (the bookcase), library.py (all books, search),
                       book.py (one book's card), add_book.py, series.py,
                       statistics.py
  api.py               the only module that calls the backend; checks replies, names failures
  books_data.py        the cached data every page shares, error messages, after-save messages
  book_form.py         the add/edit form, and how a failed save is shown
  book_editor.py       editing a book on its card: save only the changes, delete after "Yes"
  add_cover.py         the cover spot of "Add a book": the best cover found, or another
  quick.py             the "I started a new book" and "I finished it" windows
  cover_picker.py      choosing a book's cover
  bookcase_view.py     the home page bookcase: shelves, arrows, a link on every book
  forms.py             what is sent, and the 422 in words (no Streamlit, no HTTP)
  stats.py, filters.py the numbers, search, dates and labels (no Streamlit, no HTTP)
  design.py            the look: CSS and HTML pieces (no Streamlit, no HTTP)
  i18n.py, genres.py   every text in Hebrew and English; the genre list
  quotes.py            real quotes about reading, for the menu and home page
  analytics.py         PostHog events: off without a key, no personal data
  tests/               AppTest and unit tests against a fake backend (no server)
  e2e/                 Playwright tests against real servers and a temporary database
  scripts/             break_checks.py: the deliberate breaks
  .streamlit/          port 8501, the colors and the Heebo font
  Dockerfile           Python 3.14 + uv, non-root user, listens on $PORT
docs/SPEC.md           product specification and requirement checklist
docs/EX2-PLAN.md       EX2 plan: requirements, extras and task list (Hebrew)
docs/TEST-BREAKS.md    every deliberate break and the test that caught it
docs/INCIDENTS.md      problems on the live site: what was seen, the cause, the fix
```

## AI-use note

- **Tools:** Claude Code (Anthropic).
- **Help received:** extracting the assignment requirements from the course site; drafting
  the specification; writing the backend code, tests, Dockerfile, CI workflow and this README
  in small, pre-agreed steps, each in its own pull request with an explanation of every change.
  For EX2: the Streamlit site and its design, the Hebrew and English texts, the Render and
  Neon deployment, the PostHog analytics, the AppTest and Playwright tests, and finding the
  causes of the live-site incidents. Some steps ran in parallel Claude Code sessions, each in
  its own branch (and its own folder) and its own pull request.
- **Checks performed:**
  - every change was reviewed and merged by me through a pull request;
  - each test was shown to fail by breaking the rule it protects on purpose
    (recorded in each PR description), and CI was shown to go red on a broken commit;
  - every step was also run by hand: the real server with `curl` and `/docs`,
    a restart that keeps data, the Docker container recreated on the same volume;
  - the site was checked on the live deployment after each merge, and the events were
    checked in PostHog; problems found there are in [docs/INCIDENTS.md](docs/INCIDENTS.md);
  - `scripts/break_checks.py` and the e2e breaks show that the tests catch real bugs
    ([docs/TEST-BREAKS.md](docs/TEST-BREAKS.md));
  - this README was followed from a clean clone before submission.

## Open-source contributions

Three merged pull requests, each in the project's official repository and merged into
its main development branch (`main`).

| Student (GitHub) | Repository | License | Stars (date checked) | PR | Summary | Merge evidence |
|---|---|---|---|---|---|---|
| Ron ([@ron14y-sys](https://github.com/ron14y-sys)) | [apache/airflow](https://github.com/apache/airflow) | [Apache-2.0](https://github.com/apache/airflow/blob/main/LICENSE) | 47,756 (30 Nov 2026) | [#76562](https://github.com/apache/airflow/pull/76562) | UI: completed the missing Hebrew (`he`) translations of the Airflow web interface, in 8 locale files | Merged 11 Nov 2026 into `main` as [`961da0f`](https://github.com/apache/airflow/commit/961da0f3b104f1fa6fbd96ae43cd36eca9e9c991) |
| Ron ([@ron14y-sys](https://github.com/ron14y-sys)) | [python-poetry/poetry](https://github.com/python-poetry/poetry) | [MIT](https://github.com/python-poetry/poetry/blob/main/LICENSE) | 34,316 (30 Nov 2026) | [#11212](https://github.com/python-poetry/poetry/pull/11212) | Tests: the source tests now check the expected priority (`tests/config/test_source.py`) | Merged 9 Nov 2026 into `main` as [`eb98043`](https://github.com/python-poetry/poetry/commit/eb98043ef46be3d509be285cf00c5972c09c1ce3) |
| Ron ([@ron14y-sys](https://github.com/ron14y-sys)) | [python-poetry/poetry](https://github.com/python-poetry/poetry) | [MIT](https://github.com/python-poetry/poetry/blob/main/LICENSE) | 34,316 (30 Nov 2026) | [#11210](https://github.com/python-poetry/poetry/pull/11210) | Tests: removed an unnecessary `if` statement in `test_find_packages_only_prereleases` | Merged 9 Nov 2026 into `main` as [`9a4453d`](https://github.com/python-poetry/poetry/commit/9a4453d8c6d035c7c412bdd3ba4ab6a67e3d743c) |

To check it again (each prints `MERGED main`, then `ahead`, meaning `main` contains the merge commit):

```bash
gh pr view 76562 -R apache/airflow --json state,baseRefName --jq '"\(.state) \(.baseRefName)"'
gh api repos/apache/airflow/compare/961da0f3b104f1fa6fbd96ae43cd36eca9e9c991...main --jq .status
```

The same for `python-poetry/poetry` with PR `11212` / commit `eb98043ef46be3d509be285cf00c5972c09c1ce3`
and PR `11210` / commit `9a4453d8c6d035c7c412bdd3ba4ab6a67e3d743c`. Both repositories are
originals (not forks), well above 10,000 stars. The PRs were opened on 5 Nov 2026; the
star counts above were read on 30 Nov 2026.
