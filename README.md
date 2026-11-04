# BookNest

A personal reading tracker: keep a library of the books you finished with star ratings
and reviews, follow your progress through each series, see which authors you love most,
and get AI recommendations for real books you have not read yet.

Built for the EASS course (HIT, Class X, 2026–2027) with FastAPI, Pydantic,
Pydantic AI and Docker.

> **Status:** planning. The full scope, API and requirement checklist are in
> [docs/SPEC.md](docs/SPEC.md).

## Features

- **Library:** add, edit and delete books; mark a book as reading or finished, with
  start and finish dates that show how long it took; rate it 1–5 stars and write a review.
- **Series tracking:** see where you are in each series, the next book, books you
  have not read yet and books not released yet.
- **Favorite authors:** ranked automatically from the books you read and how you rated them.
- **AI recommendations:** an agent suggests real, published books based on your authors,
  genres, ratings and reviews, each with a reason.
- **AI series suggestions:** the agent proposes missing books in a series; you confirm
  before anything is saved.

## Architecture

```
Browser ──> frontend (Streamlit, :8501) ──> backend (FastAPI, :8000) ──> ai-service (Pydantic AI, :8001)
                                                   │
                                                   └── SQLite (owned by the backend only)
```

The frontend talks only to the backend. Only the backend reads and writes the database.
The ai-service returns candidates; the backend validates them before saving.

## Run

_Added with EX1._

## Test

_Added with EX1._

## AI-use note

- **Tools:** Claude Code (Anthropic).
- **Help received:** extracting the assignment requirements from the course site,
  drafting the product specification and requirement checklist.
- **Checks performed:** the requirement checklist in [docs/SPEC.md](docs/SPEC.md)
  was compared against the course guide and each lecture's completion check.

## Open-source contributions

| Student (GitHub) | Repository | License | Stars (date checked) | PR | Summary | Merge evidence |
|---|---|---|---|---|---|---|
| @ron14y-sys | — | — | — | — | — | — |
