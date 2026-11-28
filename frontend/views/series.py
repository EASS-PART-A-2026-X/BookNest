"""Series: one card per series in the chosen language, two to a row as in Codex's
design: its covers, progress and what's next."""

import streamlit as st

from books_data import load_books, load_or_stop, load_series, show_flash
from design import cover_stack, eyebrow, page_lead, status_chips
from filters import stars
from i18n import STATUS_LABELS, Lang, t
from stats import series_books

lang: Lang = st.session_state["lang"]  # set by the language button in streamlit_app.py
show_flash()

st.html(eyebrow(t("series.eyebrow", lang)))
st.title(t("series.title", lang))
st.html(page_lead(t("series.lead", lang)))

all_series = load_or_stop(lang, load_series)
if not all_series:
    st.info(
        t("series.empty.body", lang),
        title=t("series.empty.title", lang),
        icon=":material/auto_stories:",
    )
    st.page_link("views/add_book.py", label=t("nav.add", lang), icon=":material/add:")
    st.stop()

books = load_or_stop(lang, load_books)
labels = STATUS_LABELS[lang]

columns = st.columns(2, gap="medium")
for index, series in enumerate(all_series):
    in_order = series_books(books, series.name)
    with columns[index % 2].container(key=f"tile_series_{index}"):
        st.subheader(series.name)
        if in_order:
            st.caption(
                t("series.by", lang, author=in_order[0].author, count=len(in_order))
            )
            st.html(cover_stack(in_order))
        progress = series.read_count / series.known_count if series.known_count else 0
        st.progress(
            progress,
            text=t(
                "series.progress",
                lang,
                read=series.read_count,
                known=series.known_count,
            ),
        )
        if series.next_to_read is not None:
            st.markdown(t("series.next", lang, title=series.next_to_read.title))
        elif series.read_count == series.known_count:
            st.markdown(t("series.done", lang))
        notes = []
        if series.missing_positions:
            positions = ", ".join(
                t("series.position", lang, n=n) for n in series.missing_positions
            )
            notes.append(t("series.missing", lang, positions=positions))
        if series.upcoming_count:
            notes.append(t("series.upcoming", lang, count=series.upcoming_count))
        if notes:
            st.caption(" · ".join(notes))
        st.html(
            status_chips(
                [
                    (f"#{b.series_position} {labels[b.status]}", b.status)
                    for b in in_order
                    if b.series_position
                ]
            )
        )
        with st.expander(t("series.books", lang)):
            for book in in_order:
                # "1\." not "1.": a plain line, not a numbered list, which in
                # Hebrew puts the number far from the title
                number = f"{book.series_position}\\. " if book.series_position else ""
                rating = f" {stars(book.rating)}" if book.rating else ""
                st.markdown(f"{number}{book.title} · {labels[book.status]}{rating}")
