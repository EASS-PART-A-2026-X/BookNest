"""Book covers: find one by title and author, in Google Books, then Open Library.

Google Books (developers.google.com/books/docs/v1/using) has many Hebrew
editions. It needs a key: GOOGLE_BOOKS_API_KEY, set on the server only (Render's
Environment tab), never in the code or the browser. Without a key it is skipped.

Open Library is free and keyless: openlibrary.org/dev/docs/api/search finds the
book, and its `cover_i` names an image on covers.openlibrary.org.

Only the backend searches; the browser then loads the image straight from
Google or Open Library. A lookup that fails, times out or finds nothing gives
None, and the book is saved without a cover: a cover is never a reason to fail
a save. What is still not found, the user can paste as a link in the form.
"""

import logging
import os
from typing import Any

import httpx

log = logging.getLogger(__name__)

GOOGLE_URL = "https://www.googleapis.com/books/v1/volumes"
SEARCH_URL = "https://openlibrary.org/search.json"
COVER_URL = "https://covers.openlibrary.org/b/id/{cover_id}-L.jpg"
TIMEOUT = 4.0  # seconds per search; adding a book should stay quick
# Open Library asks automated clients to say who they are
HEADERS = {"User-Agent": "BookNest/1.0 (personal reading library)"}


def lookup_enabled() -> bool:
    """COVER_LOOKUP=0 turns the search off (tests, or a site with no internet)."""
    return os.getenv("COVER_LOOKUP", "1") != "0"


def google_key() -> str | None:
    """The Google Books key, or None: then only Open Library is asked."""
    return os.getenv("GOOGLE_BOOKS_API_KEY", "").strip() or None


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


def google_cover_from_reply(data: Any) -> str | None:
    """The cover of the first volume in a Google Books reply that has one, as
    https and without the page-curl effect Google draws on some images."""
    items = data.get("items") if isinstance(data, dict) else None
    for item in items or []:
        info = item.get("volumeInfo") if isinstance(item, dict) else None
        links = info.get("imageLinks") if isinstance(info, dict) else None
        if not isinstance(links, dict):
            continue
        link = links.get("thumbnail") or links.get("smallThumbnail")
        if isinstance(link, str) and link.startswith(("http://", "https://")):
            link = "https://" + link.split("://", 1)[1]
            return link.replace("&edge=curl", "")
    return None


def search_google(http: httpx.Client, title: str, author: str, key: str) -> str | None:
    for variant in title_variants(title):
        query = f'intitle:"{variant}" inauthor:"{author}"'
        params = {"q": query, "maxResults": "5", "printType": "books", "key": key}
        reply = http.get(GOOGLE_URL, params=params)
        reply.raise_for_status()
        cover = google_cover_from_reply(reply.json())
        if cover is not None:
            return cover
    return None


def search_open_library(http: httpx.Client, title: str, author: str) -> str | None:
    for variant in title_variants(title):
        params = {"title": variant, "author": author, "fields": "cover_i"}
        reply = http.get(SEARCH_URL, params=params | {"limit": "5"})
        reply.raise_for_status()
        cover = cover_from_reply(reply.json())
        if cover is not None:
            return cover
    return None


def find_cover(
    title: str, author: str, client: httpx.Client | None = None
) -> str | None:
    """A cover image URL for the book, or None. Never raises.

    Google Books first (when there is a key), then Open Library. A source that
    fails only skips to the next one."""
    own = client is None
    http = client or httpx.Client(timeout=TIMEOUT, headers=HEADERS)
    key = google_key()
    try:
        for source in ("Google Books", "Open Library"):
            if source == "Google Books" and key is None:
                continue
            try:
                if key is not None and source == "Google Books":
                    cover = search_google(http, title, author, key)
                else:
                    cover = search_open_library(http, title, author)
            except (httpx.HTTPError, ValueError) as exc:  # ValueError: not JSON
                # the type and status only: the URL would carry the key
                code = getattr(getattr(exc, "response", None), "status_code", "")
                log.warning(
                    "%s cover lookup failed: %s %s", source, type(exc).__name__, code
                )
                continue
            if cover is not None:
                return cover
        return None
    finally:
        if own:
            http.close()
