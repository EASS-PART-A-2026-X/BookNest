"""Home: a few numbers, then a bookcase whose gold books are the way in.

The decorations are HTML (design.py); the gold books are real Streamlit buttons,
dressed as books by CSS through their keys (.st-key-nav_*)."""

from datetime import date

import streamlit as st

from analytics import track
from books_data import load_books, load_or_stop, load_series, show_flash
from design import NavSlot, bookcase, nav_style, sparkles
from filters import stars
from i18n import Lang, t
from stats import average_rating, current_series, read_this_year, shelf_books

lang: Lang = st.session_state["lang"]  # set by the language button in streamlit_app.py
show_flash()

# Where each gold book leads; the three shelves share one page (?shelf=)
PAGES = {
    "finished": "views/shelf.py",
    "reading": "views/shelf.py",
    "want": "views/shelf.py",
    "series": "views/series.py",
    "stats": "views/statistics.py",
}

st.title(t("home.title", lang))
st.caption(t("home.sub", lang))

books = load_or_stop(lang, load_books)
series = load_or_stop(lang, load_series)

plaques = st.container(horizontal=True)
plaques.metric(
    t("stats.this_year", lang), read_this_year(books, date.today()), border=True
)
average = average_rating(books)
plaques.metric(
    t("stats.average", lang),
    "—" if average is None else f"{average:.1f}",
    delta=None if average is None else stars(round(average)),
    delta_color="off",
    delta_arrow="off",
    border=True,
)
with plaques.container(border=True, key="tile_series"):
    active = current_series(series)
    if active is None:
        st.caption(t("home.series", lang))
        st.markdown(t("home.series.none", lang))
    else:
        st.caption(f"{t('home.series', lang)}: **{active.name}**")
        st.progress(
            active.read_count / active.known_count,
            text=t(
                "series.progress",
                lang,
                read=active.read_count,
                known=active.known_count,
            ),
        )

if not books:
    st.info(t("home.empty", lang), icon=":material/menu_book:")
    st.page_link("views/add_book.py", label=t("empty.add", lang), icon=":material/add:")

counts = {
    "finished": len(shelf_books(books, "finished")),
    "reading": len(shelf_books(books, "reading")),
    "want": len(shelf_books(books, "want")),
    "series": len(series),
    "stats": len(shelf_books(books, "finished")),
}

st.html(nav_style())
with st.container(key="bookcase", gap=None):
    for number, parts in enumerate(bookcase(), start=1):
        shelf = st.container(
            horizontal=True,
            horizontal_alignment="center",
            vertical_alignment="bottom",
            key=f"shelf_{number}",
        )
        for part in parts:
            if isinstance(part, NavSlot):
                target = part.target
                label = t(
                    "gold.label",
                    lang,
                    name=t(f"gold.{target}", lang),
                    count=counts[target],
                )
                if shelf.button(label, key=f"nav_{target}", help=t("gold.help", lang)):
                    track("gold_book_clicked", target=target)
                    # ?lang= comes along by itself: it is bound to the language
                    # button. Never query_params=None: that tries to clear ?lang=
                    # too, which Streamlit refuses
                    on_shelf = PAGES[target] == "views/shelf.py"
                    st.switch_page(
                        PAGES[target],
                        query_params={"shelf": target} if on_shelf else {},
                    )
            else:
                shelf.html(part, width="content")
    with st.container(key="sparkles"):
        st.html(sparkles())
st.caption(t("home.hint", lang))
