"""BookNest frontend entry point: page setup and navigation.

Run from frontend/:  uv run streamlit run streamlit_app.py
"""

import streamlit as st

st.set_page_config(page_title="BookNest", page_icon="📚", layout="wide")

library = st.Page("pages/library.py", title="Library", icon="📚", default=True)
page = st.navigation([library])
page.run()
