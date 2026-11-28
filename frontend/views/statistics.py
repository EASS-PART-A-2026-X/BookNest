"""Statistics: a few numbers about my reading, and my authors."""

from datetime import date

import streamlit as st

from books_data import load_authors, load_books, load_or_stop, load_series, show_flash
from design import (
    bars,
    card_head,
    cover_stack,
    eyebrow,
    insight,
    month_chart,
    page_lead,
)
from filters import stars
from i18n import STATUS_LABELS, Lang, t
from stats import (
    active_series,
    average_days,
    average_rating,
    finished_by_author,
    finished_by_genre,
    finished_per_year,
    finished_years,
    five_stars,
    in_period,
    pace_year,
    per_month,
    rated,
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

by_genre = finished_by_genre(books, lang)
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

# --- the reading story: everything below follows the chosen period ---
years = finished_years(books)
year = st.selectbox(
    t("stats.period", lang),
    [None, *years],
    format_func=lambda y: t("stats.period.all", lang) if y is None else str(y),
    key="period",
)
story = in_period(books, year)
story_genres = finished_by_genre(story, lang)
story_authors = finished_by_author(story)

genre, author = top(story_genres), top(story_authors)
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


def card(number: int, head: str, body: str, note: str = "") -> None:
    """One white card: its head, its chart, and a quiet note under it."""
    with st.container(key=f"tile_chart_{number}"):
        st.html(head)
        st.html(body)
        if note:
            st.caption(note)


left, right = st.columns(2)
with left:
    card(
        0,
        card_head(t("stats.genre.eyebrow", lang), t("stats.genre.title", lang)),
        bars(story_genres, none, total=len(story)),
        t("stats.genre.note", lang),
    )
with right:
    card(
        1,
        card_head(t("stats.author.eyebrow", lang), t("stats.author.title", lang)),
        bars(story_authors, none, total=len(story)),
        t("stats.author.note", lang),
    )

left, right = st.columns(2)
shown_year = pace_year(books, year, date.today())
with left:
    if shown_year is None:
        pace, badge = f'<p class="muted">{none}</p>', ""
    else:
        months = per_month(books, shown_year)
        pace = month_chart(months, t("stats.months", lang).split(","))
        badge = t("stats.pace.total", lang, n=sum(months))
    card(
        2,
        card_head(
            t("stats.pace.eyebrow", lang),
            t("stats.pace.title", lang, year=shown_year or date.today().year),
            badge,
        ),
        pace,
        t("stats.pace.note", lang),
    )
with right:
    card(
        3,
        card_head(t("stats.rating.eyebrow", lang), t("stats.rating.title", lang)),
        bars([(stars(n), count) for n, count in rating_counts(story)], none, True),
        t(
            "stats.rating.note",
            lang,
            rated=rated(story),
            total=len(story),
            waiting=len(story) - rated(story),
        ),
    )

five = five_stars(story)
card(
    4,
    card_head(t("stats.five.eyebrow", lang), t("stats.five.title", lang)),
    cover_stack(five, limit=8)
    if five
    else f'<p class="muted">{t("stats.five.none", lang)}</p>',
)

# --- all years, all statuses ---
labels = STATUS_LABELS[lang]
left, right = st.columns(2)
with left:
    card(
        5,
        card_head(t("stats.more.eyebrow", lang), t("stats.by_year", lang)),
        bars(finished_per_year(books), none),
    )
with right:
    card(
        6,
        card_head(t("stats.more.eyebrow", lang), t("stats.by_status", lang)),
        bars([(labels[s], n) for s, n in status_counts(books)], none),
    )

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
        t("column.favorite", lang): "★" if author.is_favorite else "",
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
st.caption(t("stats.footnote", lang))
