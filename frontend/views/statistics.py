"""Statistics: a few numbers about my reading, and my authors."""

from datetime import date

import streamlit as st

from books_data import load_authors, load_books, load_or_stop, load_series, show_flash
from design import bars, eyebrow, insight, page_lead
from filters import stars
from i18n import STATUS_LABELS, Lang, t
from stats import (
    active_series,
    average_days,
    average_rating,
    finished_by_author,
    finished_by_genre,
    finished_per_year,
    rating_counts,
    read_this_year,
    reading_now,
    status_counts,
    top,
)

lang: Lang = st.session_state["lang"]  # set by the language button in streamlit_app.py
show_flash()

st.html(eyebrow(t("stats.eyebrow", lang)))
st.title(t("stats.title", lang))
st.html(page_lead(t("stats.lead", lang)))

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

by_genre = finished_by_genre(books)
by_author = finished_by_author(books)
none = t("stats.none", lang)
favourites = st.container(horizontal=True)
for label, best in (
    (t("stats.top_genre", lang), top(by_genre)),
    (t("stats.top_author", lang), top(by_author)),
):
    favourites.metric(
        label,
        none if best is None else best[0],
        delta=None if best is None else t("stats.read_n", lang, n=best[1]),
        delta_color="off",
        delta_arrow="off",
        border=True,
    )
days = average_days(books)
favourites.metric(
    t("stats.avg_days", lang),
    "—" if days is None else t("stats.days", lang, n=days),
    border=True,
)
favourites.metric(t("stats.total", lang), len(books), border=True)

genre, author = top(by_genre), top(by_author)
if genre is not None and author is not None:
    st.html(
        insight(
            t("stats.taste.title", lang),
            t(
                "stats.taste.body",
                lang,
                genre=genre[0],
                genre_n=genre[1],
                author=author[0],
                author_n=author[1],
            ),
        )
    )

labels = STATUS_LABELS[lang]
charts = [
    (t("stats.by_genre", lang), bars(by_genre, none)),
    (t("stats.by_author", lang), bars(by_author, none)),
    (t("stats.by_year", lang), bars(finished_per_year(books), none)),
    (
        t("stats.by_rating", lang),
        bars([(stars(n), count) for n, count in rating_counts(books)], none, True),
    ),
]
left, right = st.columns(2)
for number, (title, chart) in enumerate(charts):
    with (left if number % 2 == 0 else right).container(key=f"tile_chart_{number}"):
        st.markdown(f"**{title}**")
        st.html(chart)
with st.container(key="tile_status"):
    st.markdown(f"**{t('stats.by_status', lang)}**")
    st.html(bars([(labels[s], n) for s, n in status_counts(books)], none))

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
