"""Statistics: a few numbers about my reading, and my authors."""

from datetime import date

import streamlit as st

from books_data import load_authors, load_books, load_or_stop, load_series, show_flash
from filters import stars
from i18n import Lang, t
from stats import active_series, average_rating, read_this_year, reading_now

lang: Lang = st.session_state["lang"]  # set by the language button in streamlit_app.py
show_flash()

st.title(t("stats.title", lang))

books = load_or_stop(lang, load_books)
series = load_or_stop(lang, load_series)
authors = load_or_stop(lang, load_authors)

average = average_rating(books)
numbers = st.container(horizontal=True)
numbers.metric(
    t("stats.this_year", lang), read_this_year(books, date.today()), border=True
)
numbers.metric(t("stats.reading", lang), reading_now(books), border=True)
numbers.metric(
    t("stats.average", lang),
    "—" if average is None else f"{average:.1f} ★",
    border=True,
)
numbers.metric(t("stats.active_series", lang), active_series(series), border=True)

st.subheader(t("stats.authors", lang))
if not authors:
    st.info(
        t("stats.empty.body", lang),
        title=t("stats.empty.title", lang),
        icon=":material/menu_book:",
    )
    st.stop()

rows = [
    {
        t("column.rank", lang): author.rank,
        t("column.author", lang): author.name,
        t("column.books_read", lang): author.books_read,
        t("column.average", lang): (
            "" if author.average_rating is None else stars(round(author.average_rating))
        ),
        t("column.favorite", lang): "⭐" if author.is_favorite else "",
    }
    for author in authors
]
columns = list(rows[0])
st.dataframe(
    rows,
    hide_index=True,
    width="stretch",
    # Hebrew reads from the right: the first column goes to the right edge
    column_order=columns[::-1] if lang == "he" else columns,
)
st.caption(t("stats.favorite_rule", lang))
