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
from collections.abc import Callable
from typing import Any, NamedTuple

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


class CoverOption(NamedTuple):
    """One cover to choose from: the image, and the book it belongs to."""

    url: str
    title: str
    author: str
    source: str  # "Google Books" | "Open Library"


def google_link(info: Any) -> str | None:
    """A volume's cover, as https and without the page-curl effect Google draws
    on some images."""
    links = info.get("imageLinks") if isinstance(info, dict) else None
    if not isinstance(links, dict):
        return None
    link = links.get("thumbnail") or links.get("smallThumbnail")
    if isinstance(link, str) and link.startswith(("http://", "https://")):
        return ("https://" + link.split("://", 1)[1]).replace("&edge=curl", "")
    return None


def google_options(data: Any) -> list[CoverOption]:
    """Every volume in a Google Books reply that has a cover, in reply order."""
    items = data.get("items") if isinstance(data, dict) else None
    options = []
    for item in items or []:
        info = item.get("volumeInfo") if isinstance(item, dict) else None
        link = google_link(info)
        if link is None or not isinstance(info, dict):
            continue
        authors = info.get("authors")
        author = (
            ", ".join(a for a in authors if isinstance(a, str))
            if isinstance(authors, list)
            else ""
        )
        title = info.get("title")
        title = title if isinstance(title, str) else ""
        options.append(CoverOption(link, title, author, "Google Books"))
    return options


def google_cover_from_reply(data: Any) -> str | None:
    """The cover of the first volume in a Google Books reply that has one."""
    options = google_options(data)
    return options[0].url if options else None


def open_library_options(data: Any) -> list[CoverOption]:
    """Every book in an Open Library reply that has a cover, in reply order."""
    docs = data.get("docs") if isinstance(data, dict) else None
    options = []
    for doc in docs or []:
        cover_id = doc.get("cover_i") if isinstance(doc, dict) else None
        if not isinstance(cover_id, int) or cover_id <= 0:
            continue
        names = doc.get("author_name")
        author = (
            ", ".join(n for n in names if isinstance(n, str))
            if isinstance(names, list)
            else ""
        )
        title = doc.get("title")
        title = title if isinstance(title, str) else ""
        url = COVER_URL.format(cover_id=cover_id)
        options.append(CoverOption(url, title, author, "Open Library"))
    return options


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


MAX_OPTIONS = 12


def search_options(query: str, client: httpx.Client | None = None) -> list[CoverOption]:
    """Covers to choose from for a free-text search (a title, an author, or
    both), Google Books first, then Open Library; no image twice. A loose
    search finds other books too: the user sees each one's title and picks.
    Never raises: a source that fails is skipped."""
    query = query.strip()
    if not query:
        return []
    own = client is None
    http = client or httpx.Client(timeout=TIMEOUT, headers=HEADERS)
    key = google_key()
    options: list[CoverOption] = []
    try:
        if key is not None:
            params = {"q": query, "maxResults": "20", "printType": "books", "key": key}
            options += ask(http, "Google Books", GOOGLE_URL, params, google_options)
        params = {"q": query, "fields": "cover_i,title,author_name", "limit": "20"}
        options += ask(http, "Open Library", SEARCH_URL, params, open_library_options)
    finally:
        if own:
            http.close()
    unique = {option.url: option for option in reversed(options)}  # first wins
    return [o for o in options if unique[o.url] is o][:MAX_OPTIONS]


def ask(
    http: httpx.Client,
    source: str,
    url: str,
    params: dict[str, str],
    parse: Callable[[Any], list[CoverOption]],
) -> list[CoverOption]:
    try:
        reply = http.get(url, params=params)
        reply.raise_for_status()
        return parse(reply.json())
    except (httpx.HTTPError, ValueError) as exc:  # ValueError: not JSON
        code = getattr(getattr(exc, "response", None), "status_code", "")
        log.warning("%s cover search failed: %s %s", source, type(exc).__name__, code)
        return []
