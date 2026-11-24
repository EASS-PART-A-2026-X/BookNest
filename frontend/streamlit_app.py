"""BookNest frontend entry point: page setup, language and navigation.

Run from frontend/:  uv run streamlit run streamlit_app.py
"""

import streamlit as st

from i18n import DEFAULT_LANG, LANGUAGE_NAMES, LANGUAGES, RTL_STYLE, t

st.set_page_config(page_title="BookNest", page_icon="📚", layout="wide")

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
if lang == "he":
    st.html(RTL_STYLE)

library = st.Page(
    "pages/library.py", title=t("nav.library", lang), icon="📚", default=True
)
page = st.navigation([library])
page.run()
