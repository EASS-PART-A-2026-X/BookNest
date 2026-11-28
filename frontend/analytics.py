"""Product analytics with PostHog, sent from the Streamlit server.

Responsible by design:
- Off unless POSTHOG_API_KEY is set: no key (tests, CI, a laptop) means no
  client and no network call at all.
- No personal data: only an event name and a few properties from a closed list
  (EVENTS). Anything else, like a book title, is dropped before sending.
- The visitor is a random id per browser session, linked to no person; PostHog's
  GeoIP is off, and the IP it sees is Render's anyway.
- A failure in PostHog never breaks a page.
- The log says once whether analytics is on (and to which host), and PostHog's own
  errors, like a rejected key, reach the log too. Never the key itself.
The events are listed in the README (Analytics).
"""

import logging
import os
import uuid
from collections.abc import MutableMapping
from functools import lru_cache
from typing import Any, cast

import streamlit as st
from posthog import Posthog

DEFAULT_HOST = "https://us.i.posthog.com"  # PostHog's US cloud, the project's region
VISITOR = "analytics_visitor"  # session_state: this session's random id
PAGE = "analytics_page"  # session_state: the page last counted as viewed

# Every event and the only properties it may carry
EVENTS: dict[str, frozenset[str]] = {
    "page_viewed": frozenset({"page", "lang"}),
    "gold_book_clicked": frozenset({"target"}),
    "book_added": frozenset({"source", "status", "lang"}),
    "book_started": frozenset({"lang"}),
    "book_finished": frozenset({"rating", "first_time", "lang"}),
    "book_updated": frozenset({"fields", "lang"}),
    "book_deleted": frozenset({"lang"}),
    "error_shown": frozenset({"kind", "page"}),
}

log = logging.getLogger("booknest.analytics")


def _show_in_log(logger: logging.Logger, level: int) -> None:
    """Python prints nothing below WARNING without a handler, and Streamlit only
    sets one up for its own logs, so give these loggers a handler of their own."""
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter("%(levelname)s %(name)s: %(message)s"))
        logger.addHandler(handler)
    logger.setLevel(level)


_show_in_log(log, logging.INFO)
_show_in_log(logging.getLogger("posthog"), logging.WARNING)  # e.g. a rejected key


@lru_cache(maxsize=4)
def _announce(on: bool, host: str) -> None:
    """Say in the log, once per setting, whether events are sent and where."""
    if on:
        log.info("PostHog: on, sending to %s", host)
    else:
        log.info("PostHog: off, no POSTHOG_API_KEY")


@lru_cache(maxsize=1)
def _client(key: str, host: str) -> Posthog:
    return Posthog(key, host=host, disable_geoip=True)


def client() -> Posthog | None:
    """The PostHog client, made once; None when there is no key."""
    key = os.getenv("POSTHOG_API_KEY", "").strip()
    host = os.getenv("POSTHOG_HOST", DEFAULT_HOST).strip() or DEFAULT_HOST
    _announce(bool(key), host)
    if not key:
        return None
    return _client(key, host)


def _session() -> MutableMapping[str, Any]:
    # tests replace this with a plain dict
    return cast(MutableMapping[str, Any], st.session_state)


def visitor_id() -> str:
    """A random id for this browser session, the same for all its events."""
    session = _session()
    if VISITOR not in session:
        session[VISITOR] = uuid.uuid4().hex
    return str(session[VISITOR])


def track(event: str, **properties: Any) -> None:
    """Send one event with only its allowed properties. An unknown event name is
    a bug in our code, so it raises (and fails a test) even with analytics off."""
    if event not in EVENTS:
        raise ValueError(f"unknown analytics event: {event}")
    posthog = client()
    if posthog is None:
        return
    allowed = {k: v for k, v in properties.items() if k in EVENTS[event]}
    try:
        posthog.capture(event, distinct_id=visitor_id(), properties=allowed)
    except Exception:  # analytics must never break a page
        log.warning("could not send %s to PostHog", event, exc_info=True)


def page_viewed(page: str, lang: str) -> None:
    """Count a page once when the visitor moves to it, not on every click."""
    session = _session()
    if session.get(PAGE) == page:
        return
    session[PAGE] = page
    track("page_viewed", page=page, lang=lang)


def current_page() -> str:
    return str(_session().get(PAGE, ""))
