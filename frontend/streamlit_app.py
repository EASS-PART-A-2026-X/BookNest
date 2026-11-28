"""BookNest frontend entry point: page setup, language and navigation.

Run from frontend/:  uv run streamlit run streamlit_app.py
"""

import html

import streamlit as st

from analytics import page_viewed
from api import wake_url
from design import SITE_STYLE, sidebar_brand, sidebar_quote
from i18n import DEFAULT_LANG, LANGUAGE_NAMES, LANGUAGES, RTL_STYLE, t

st.set_page_config(page_title="BookNest", page_icon="📚", layout="wide")

# Wake the API from the visitor's browser. On Render's free plan a sleeping API
# is woken only by requests from outside Render; requests from this site (inside
# Render) get a 502 and never wake it (docs/INCIDENTS.md, 25 Nov). So the browser
# asks for /health once, and the page's own retries (api.py) then find the API
# up, about 20 s later. The answer is ignored; the API address is public anyway.
st.html(f'<img src="{html.escape(wake_url())}" alt="" hidden>')

# The top row of every page: "Add a book" and the language button, at the end
# of the line (left in Hebrew, right in English). bind: the language lives in
# the URL (?lang=English), so a reload or a shared link keeps it; Hebrew needs
# no param. The link is added below, once the pages are known
top_row = st.container(
    horizontal=True,
    horizontal_alignment="right",
    vertical_alignment="center",
    key="top_row",
)
add_slot = top_row.container(width="content")
lang = top_row.segmented_control(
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

# The menu, in two sections like Codex's design
pages = {
    t("nav.section.world", lang): [
        st.Page(
            "views/home.py",
            title=t("nav.home", lang),
            icon=":material/shelves:",
            default=True,
        ),
        st.Page(
            "views/library.py", title=t("nav.library", lang), icon=":material/book_2:"
        ),
        st.Page(
            "views/series.py", title=t("nav.series", lang), icon=":material/stacks:"
        ),
        st.Page(
            "views/statistics.py",
            title=t("nav.stats", lang),
            icon=":material/bar_chart:",
        ),
    ],
    t("nav.section.more", lang): [
        st.Page(
            "views/add_book.py", title=t("nav.add", lang), icon=":material/add_circle:"
        ),
        st.Page(
            "views/edit_book.py", title=t("nav.edit", lang), icon=":material/edit:"
        ),
        # Reached from the home page and the book cards, not from the menu
        st.Page("views/shelf.py", url_path="shelf", visibility="hidden"),
        st.Page("views/book.py", url_path="book", visibility="hidden"),
    ],
}
page = st.navigation(pages)
with st.sidebar:
    st.html(sidebar_brand(t("brand.tagline", lang)))
    with st.container(key="side_quote"):
        st.html(sidebar_quote(t("side.quote", lang), t("side.signoff", lang)))
add_slot.page_link("views/add_book.py", label=t("nav.add", lang), icon=":material/add:")
page_viewed(page.url_path or "home", lang)
page.run()
