"""BookNest frontend entry point: page setup, language and navigation.

Run from frontend/:  uv run streamlit run streamlit_app.py
"""

import html

import streamlit as st

from analytics import page_viewed
from api import wake_url
from design import SITE_STYLE
from i18n import DEFAULT_LANG, LANGUAGE_NAMES, LANGUAGES, RTL_STYLE, t

st.set_page_config(page_title="BookNest", page_icon="📚", layout="wide")

# Wake the API from the visitor's browser. On Render's free plan a sleeping API
# is woken only by requests from outside Render; requests from this site (inside
# Render) get a 502 and never wake it (docs/INCIDENTS.md, 25 Nov). So the browser
# asks for /health once, and the page's own retries (api.py) then find the API
# up, about 20 s later. The answer is ignored; the API address is public anyway.
st.html(f'<img src="{html.escape(wake_url())}" alt="" hidden>')

# The language button sits above every page. bind: the choice lives in the URL
# (?lang=English), so a reload or a shared link keeps it; Hebrew needs no param.
# A row of its own, aligned to the end of the line (left in Hebrew, right in
# English), and as wide as the button needs, so it is never cut off
language_row = st.container(horizontal=True, horizontal_alignment="right")
lang = language_row.segmented_control(
    "Language",
    options=LANGUAGES,
    format_func=LANGUAGE_NAMES.__getitem__,
    default=DEFAULT_LANG,
    required=True,
    key="lang",
    bind="query-params",
    label_visibility="collapsed",
)
st.html(SITE_STYLE)
if lang == "he":
    st.html(RTL_STYLE)

pages = [
    st.Page("views/home.py", title=t("nav.home", lang), icon="🏠", default=True),
    st.Page("views/library.py", title=t("nav.library", lang), icon="📚"),
    st.Page("views/series.py", title=t("nav.series", lang), icon="📖"),
    st.Page("views/statistics.py", title=t("nav.stats", lang), icon="📊"),
    st.Page("views/add_book.py", title=t("nav.add", lang), icon="➕"),
    st.Page("views/edit_book.py", title=t("nav.edit", lang), icon="✏️"),
]
# Reached from the gold books on the home page, not from the menu
pages.append(st.Page("views/shelf.py", url_path="shelf", visibility="hidden"))
pages.append(st.Page("views/book.py", url_path="book", visibility="hidden"))
page = st.navigation(pages)
page_viewed(page.url_path or "home", lang)
page.run()
