"""The cover of a new book, at the top of "Add a book".

An empty spot waits for a cover. "Find a cover" searches the title and author
typed so far and shows the cover that looks right, large, with "Use this
cover"; "Other covers" shows the rest, and the search can be changed. A chosen
cover fills the spot at once and goes into the form's cover link, so it is
saved with the book. Nothing chosen: the server looks for one after saving,
as before. Streamlit only; the HTTP calls stay in api.py.
"""

import streamlit as st

import api
from book_form import show_save_error
from cover_picker import search, thumb
from design import cover_slot
from i18n import Lang, t

OPEN = "add_cover_open"  # session_state: the form (its prefix) whose search is open


def _keys(prefix: str) -> dict[str, str]:
    return {
        "url": f"{prefix}-cover_url",  # the form's own cover link field
        "query": f"{prefix}-cover-q",
        "more": f"{prefix}-cover-more",
    }


def _open(prefix: str) -> None:
    """Search what was typed so far: the title and the author."""
    keys = _keys(prefix)
    typed = (
        st.session_state.get(f"{prefix}-title", ""),
        st.session_state.get(f"{prefix}-author", ""),
    )
    st.session_state[keys["query"]] = " ".join(p.strip() for p in typed if p.strip())
    st.session_state[keys["more"]] = False
    st.session_state[OPEN] = prefix


def _close() -> None:
    st.session_state.pop(OPEN, None)


def _use(prefix: str, url: str) -> None:
    # a button's callback runs before the form is drawn, so the field can change
    st.session_state[_keys(prefix)["url"]] = url
    _close()


def _remove(prefix: str) -> None:
    st.session_state[_keys(prefix)["url"]] = ""


def _show_more(prefix: str) -> None:
    st.session_state[_keys(prefix)["more"]] = True


def add_cover(prefix: str, lang: Lang) -> None:
    """The spot, its buttons, and the search under it when open."""
    keys = _keys(prefix)
    url = str(st.session_state.get(keys["url"]) or "").strip()
    with st.container(
        horizontal=True, vertical_alignment="center", key="add_cover", gap="medium"
    ):
        st.html(cover_slot(url, t("add.cover.waiting", lang)), width="content")
        with st.container(width="content", gap="small"):
            st.button(
                t("add.cover.change" if url else "add.cover.find", lang),
                icon=":material/image_search:",
                key="add_find_cover",
                on_click=_open,
                args=(prefix,),
            )
            if url:
                st.button(
                    t("add.cover.remove", lang),
                    icon=":material/hide_image:",
                    key="add_remove_cover",
                    type="tertiary",
                    on_click=_remove,
                    args=(prefix,),
                )
    if st.session_state.get(OPEN) == prefix:
        _search(prefix, lang)


def _search(prefix: str, lang: Lang) -> None:
    keys = _keys(prefix)
    with st.container(key="add_picker", border=True):
        head, close = st.columns([5, 1], vertical_alignment="center")
        head.subheader(t("picker.title", lang))
        close.button(t("picker.close", lang), key="add_picker_close", on_click=_close)
        with st.form(key="add_picker_search", border=False):
            box, go = st.columns([5, 1], vertical_alignment="bottom")
            query = box.text_input(t("picker.search", lang), key=keys["query"])
            go.form_submit_button(
                t("picker.go", lang), icon=":material/search:", width="stretch"
            )
        if not query.strip():
            st.info(t("add.cover.need_title", lang), icon=":material/edit:")
            return
        try:
            with st.spinner(t("picker.searching", lang)):
                choices = search(query.strip())
        except api.ApiError as exc:
            show_save_error(exc, lang, {})
            return
        if not choices:
            st.info(t("picker.none", lang), icon=":material/image_not_supported:")
            return

        # the cover that looks right: the first one found, large
        best, rest = choices[0], choices[1:]
        with st.container(
            horizontal=True, vertical_alignment="center", key="add_best", gap="large"
        ):
            st.html(
                thumb(best.url, best.title, best.author, best.source), width="content"
            )
            with st.container(width="content"):
                st.caption(t("add.cover.best", lang))
                st.button(
                    t("picker.use", lang),
                    type="primary",
                    icon=":material/check:",
                    key="add_use_best",
                    on_click=_use,
                    args=(prefix, best.url),
                )
                if rest and not st.session_state.get(keys["more"]):
                    st.button(
                        t("add.cover.more", lang, count=len(rest)),
                        key="add_more_covers",
                        on_click=_show_more,
                        args=(prefix,),
                    )
        if not rest or not st.session_state.get(keys["more"]):
            return
        st.caption(t("picker.hint", lang))
        columns = 4
        for start in range(0, len(rest), columns):
            row = st.columns(columns)
            for column, (i, choice) in zip(
                row, enumerate(rest[start : start + columns], 1 + start), strict=False
            ):
                column.html(
                    thumb(choice.url, choice.title, choice.author, choice.source)
                )
                column.button(
                    t("picker.use", lang),
                    key=f"add_use_{i}",
                    width="stretch",
                    on_click=_use,
                    args=(prefix, choice.url),
                )
