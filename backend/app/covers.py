"""Book covers from Open Library: find one by title and author.

Free and keyless: openlibrary.org/dev/docs/api/search finds the book, and its
`cover_i` names an image on covers.openlibrary.org (/dev/docs/api/covers). Only
the backend searches; the browser then loads the image straight from
covers.openlibrary.org.

A lookup that fails, times out or finds nothing gives None, and the book is
saved without a cover: a cover is never a reason to fail a save. Hebrew titles
are rarely found; for them the user pastes a cover link in the form.
"""

import logging
import os
from typing import Any

import httpx

log = logging.getLogger(__name__)

SEARCH_URL = "https://openlibrary.org/search.json"
COVER_URL = "https://covers.openlibrary.org/b/id/{cover_id}-L.jpg"
TIMEOUT = 4.0  # seconds per search; adding a book should stay quick
# Open Library asks automated clients to say who they are
HEADERS = {"User-Agent": "BookNest/1.0 (personal reading library)"}


def lookup_enabled() -> bool:
    """COVER_LOOKUP=0 turns the search off (tests, or a site with no internet)."""
    return os.getenv("COVER_LOOKUP", "1") != "0"


def title_variants(title: str) -> list[str]:
    """The title, then each side of a colon: 'Mistborn: The Final Empire' is
    listed in Open Library as 'The Final Empire'."""
    variants = [title]
    if ":" in title:
        before, after = (part.strip() for part in title.split(":", 1))
        variants += [after, before]
    return [v for i, v in enumerate(variants) if v and v not in variants[:i]]


def cover_from_reply(data: Any) -> str | None:
    """The cover of the first book in a search reply that has one."""
    docs = data.get("docs") if isinstance(data, dict) else None
    for doc in docs or []:
        cover_id = doc.get("cover_i") if isinstance(doc, dict) else None
        if isinstance(cover_id, int) and cover_id > 0:
            return COVER_URL.format(cover_id=cover_id)
    return None


def find_cover(
    title: str, author: str, client: httpx.Client | None = None
) -> str | None:
    """A cover image URL for the book, or None. Never raises."""
    own = client is None
    http = client or httpx.Client(timeout=TIMEOUT, headers=HEADERS)
    try:
        for variant in title_variants(title):
            params = {"title": variant, "author": author, "fields": "cover_i"}
            reply = http.get(SEARCH_URL, params=params | {"limit": "5"})
            reply.raise_for_status()
            cover = cover_from_reply(reply.json())
            if cover is not None:
                return cover
        return None
    except (httpx.HTTPError, ValueError) as exc:  # ValueError: not JSON
        log.warning("cover lookup failed: %s", type(exc).__name__)
        return None
    finally:
        if own:
            http.close()
