"""The look of the site: CSS, the menu, the home page hero, book covers and bars.

Plain strings of HTML and CSS, with no Streamlit and no HTTP, so they are easy to
test. No JavaScript: every movement is a CSS animation, and visitors who asked
their computer for less motion get none (prefers-reduced-motion).
The design follows Codex's handoff (Nov 2026): deep green, gold and ivory, with
one font everywhere: Heebo.
"""

from html import escape

from api import Book, Status

# Spine and cover colours: emerald, gold and ivory, with a few deep accents.
# The light ones need dark text and dark pattern lines
SPINES = (
    "#235649", "#7a2e2a", "#c7a15d", "#efe6cf", "#4e7965",
    "#a8563e", "#173f32", "#5a3a4e", "#b8cbc8", "#e6dcc0",
)  # fmt: skip
LIGHT = {2, 3, 8, 9}
STATUS_COLOURS = {
    Status.FINISHED: "#285648",
    Status.READING: "#5f8a52",
    Status.WANT_TO_READ: "#a07c3c",
    Status.UNRELEASED: "#8c80a4",
}


def cover(book: Book, classes: str, inner: str = "") -> str:
    """A book cover: the drawn one (colour, title), and over it the real image
    when the book has a cover link. If the image cannot load, the drawn cover
    shows through. Only http(s) links are used, and they are escaped."""
    colour = cover_colour(book)
    light = " lt" if colour in LIGHT else ""
    link = book.cover_url or ""
    img = (
        f'<img src="{escape(link, quote=True)}" alt="" loading="lazy" '
        'referrerpolicy="no-referrer">'
        if link.startswith(("https://", "http://"))
        else ""
    )
    return (
        f'<div class="{classes}{light}{" has-img" if img else ""}" '
        f'style="--c:{SPINES[colour]}">{inner}{img}</div>'
    )


def cover_colour(book: Book) -> int:
    """A steady spine colour per book, so its cover looks the same every visit."""
    return book.id % len(SPINES)


def book_tile(book: Book, status_label: str, rating: str) -> str:
    """One book in the home page grid: a cover on a soft stage with its status
    label in the corner, then the title, author and stars. Every text from the
    user is escaped."""
    title, author = escape(book.title), escape(book.author)
    dashed = " dashed" if book.status == Status.UNRELEASED else ""
    stars = f'<span class="stars">{rating}</span>' if rating else ""
    return (
        f'<div class="tile"><div class="stage s{book.id % 4}">'
        f'<span class="tag{dashed}" style="--c:{STATUS_COLOURS[book.status]}">'
        f"{escape(status_label)}</span>"
        f"{cover(book, 'cover', f'<span>{title}</span><small>{author}</small>')}"
        "</div>"
        f'<h3>{title}</h3><p class="author">{author}</p>{stars}</div>'
    )


def book_row(
    book: Book, status_label: str, rating: str, series: str, finished: str
) -> str:
    """One book in the All books list: a small cover, the title, author, stars,
    series and finish date, and the status label at the end of the row.
    `finished` is the formatted date line, or "" for none. All escaped."""
    title = escape(book.title)
    dashed = " dashed" if book.status == Status.UNRELEASED else ""
    extras = [f'<span class="stars">{rating}</span>'] if rating else []
    extras += [f"<span>{escape(text)}</span>" for text in (series, finished) if text]
    return (
        f'<div class="brow">{cover(book, "cover mini")}'
        f'<div class="meta"><h3>{title}</h3><p class="author">{escape(book.author)}</p>'
        f'<div class="row">{"".join(extras)}</div></div>'
        f'<span class="tag{dashed}" style="--c:{STATUS_COLOURS[book.status]}">'
        f"{escape(status_label)}</span></div>"
    )


def shelf_book(book: Book, number: str, rating: str) -> str:
    """One finished book standing on the home page bookcase, cover out: a small
    number for a series book ("" for none) and, on hover, a card with the title,
    author and stars. A Hebrew book has its spine on the right. All escaped."""
    title, author = escape(book.title), escape(book.author)
    badge = f'<span class="num">{escape(number)}</span>' if number else ""
    stars = f'<span class="stars">{rating}</span>' if rating else ""
    spine = " rtl" if book.language == "he" else ""
    words = f"<span>{title}</span><small>{author}</small>"
    return (
        f'<div class="sbook">{badge}{cover(book, f"cover{spine}", words)}'
        f'<div class="tip"><b>{title}</b>{author}{stars}</div></div>'
    )


def shelf_gap(numbers: str, label: str) -> str:
    """An empty place on the bookcase for series books not read yet, with their
    numbers ("3" or "3–4") so the order stays clear."""
    return (
        f'<div class="sbook gap"><span class="num">{escape(numbers)}</span>'
        f'<div class="cover"><span>{escape(label)}</span></div></div>'
    )


def series_line(name: str) -> str:
    """The thin gold line with the series name over its books on the bookcase."""
    return f'<div class="sline">{escape(name)}</div>'


def author_plate(name: str) -> str:
    """The brass name plate on the shelf under one author's books."""
    return f'<span class="plate">{escape(name)}</span>'


def shelf_invite(text: str, action: str) -> str:
    """The first empty shelf of the bookcase: an empty place with a "+" and
    a short invitation to add a book."""
    return (
        '<div class="sinvite"><div class="sbook gap"><div class="cover">'
        '<b aria-hidden="true">+</b></div></div>'
        f"<p>{escape(text)}<span>{escape(action)}</span></p></div>"
    )


def shelf_turn(page: int, pages: int) -> str:
    """The small "2 / 3" on a shelf that turns with arrows."""
    return f'<span class="cturn">{page} / {pages}</span>'


def cover_stack(books: list[Book], limit: int = 4) -> str:
    """Up to `limit` small covers side by side on a soft stage: the books of a
    series card, or the five-star books, in their order."""
    covers = "".join(
        cover(b, "cover", f"<span>{escape(b.title)}</span>") for b in books[:limit]
    )
    return f'<div class="covers">{covers}</div>'


def page_lead(text: str) -> str:
    """The big line under a page title, as in Codex's design."""
    return f'<p class="lead">{escape(text)}</p>'


def insight(title: str, body: str) -> str:
    """A soft green box with one short finding."""
    return (
        f'<div class="insight"><span aria-hidden="true">✧</span>'
        f"<div><h3>{escape(title)}</h3><p>{escape(body)}</p></div></div>"
    )


def hero(kicker: str, headline: str, body: str, flip: bool) -> str:
    """The illustration at the top of the home page, with words over its dark
    side. The dark side is on the right; in English the picture is mirrored,
    so the words stand on the left, where English starts."""
    lines = "<br>".join(escape(line) for line in headline.split("\n"))
    return (
        f'<div class="hero{" flip" if flip else ""}">'
        '<img src="/app/static/library.jpg" alt="" aria-hidden="true">'
        f'<div class="words"><span class="kicker">✦ {escape(kicker)}</span>'
        f"<h2>{lines}</h2><p>{escape(body)}</p></div></div>"
    )


def eyebrow(text: str) -> str:
    """The small line above a page or section title."""
    return f'<span class="eyebrow">{escape(text)}</span>'


def status_chips(items: list[tuple[str, Status]]) -> str:
    """Small labels in a row, e.g. '#1 Finished', coloured by status."""
    chips = "".join(
        f'<span class="chip" style="--c:{STATUS_COLOURS[status]}">{escape(text)}</span>'
        for text, status in items
    )
    return f'<div class="row">{chips}</div>'


def bars(
    rows: list[tuple[str, int]],
    empty: str,
    star_labels: bool = False,
    total: int | None = None,
) -> str:
    """A horizontal bar chart in HTML: one row per (label, count). The longest bar
    is the largest count. In Hebrew the page is right to left, and so are the bars.
    With `total`, each count also shows its share of it ("50%")."""
    if not rows:
        return f'<p class="muted">{escape(empty)}</p>'
    top = max(count for _, count in rows) or 1
    label_class = ' class="stars"' if star_labels else ""

    def share(count: int) -> str:
        return f"<small>{round(count / total * 100)}%</small>" if total else ""

    lines = "".join(
        f'<div class="hrow"><span{label_class}>{escape(label)}</span>'
        f'<div class="bar"><i style="--p:{round(count / top * 100)}%"></i></div>'
        f"<b>{count}</b>{share(count)}</div>"
        for label, count in rows
    )
    return f'<div class="hrows{" shares" if total else ""}">{lines}</div>'


def card_head(eyebrow_text: str, title: str, badge: str = "") -> str:
    """The top of a statistics card: a small line, a title, maybe a badge."""
    badge_html = f'<span class="badge">{escape(badge)}</span>' if badge else ""
    return (
        f'<div class="chead"><div><span class="eyebrow">{escape(eyebrow_text)}</span>'
        f"<h3>{escape(title)}</h3></div>{badge_html}</div>"
    )


def month_chart(counts: list[int], months: list[str]) -> str:
    """Twelve columns, January first (on the right in Hebrew): how many books
    were finished each month. An empty month is a pale column."""
    top = max(counts) or 1
    cols = "".join(
        f'<div class="mcol"><b>{count or ""}</b><div class="mbar">'
        f'<i style="--p:{round(count / top * 100)}%"></i></div>'
        f"<span>{escape(name)}</span></div>"
        for count, name in zip(counts, months, strict=True)
    )
    return f'<div class="months">{cols}</div>'


# --- the book card (a page from a reading journal) ---


def cover_slot(url: str, waiting: str) -> str:
    """The cover of a book being added: the chosen image, or an empty spot
    waiting for one. Only http(s) links are shown, and they are escaped."""
    if url.startswith(("https://", "http://")):
        return (
            f'<div class="cslot has-img"><img src="{escape(url, quote=True)}" '
            'alt="" referrerpolicy="no-referrer"></div>'
        )
    return (
        f'<div class="cslot"><span aria-hidden="true">+</span>'
        f"<small>{escape(waiting)}</small></div>"
    )


def big_cover(book: Book) -> str:
    """The cover that floats at the top of the book card."""
    inner = (
        f"<b>{escape(book.title)}</b><span>✦</span><span>{escape(book.author)}</span>"
    )
    return f'<div class="photo">{cover(book, "bigcover", inner)}</div>'


def journal_heading(text: str) -> str:
    return f'<h2 class="jh">{escape(text)}</h2>'


def journal_fields(rows: list[tuple[str, str]], raw: tuple[str, ...] = ()) -> str:
    """Label and value boxes. Values are escaped, except labels listed in `raw`
    (HTML this module made, like a status chip)."""
    return "".join(
        f'<div class="fld"><span class="lab">{escape(label)}</span>'
        f'<span class="val">{value if label in raw else escape(value)}</span></div>'
        for label, value in rows
    )


def chip(text: str, status: Status) -> str:
    dashed = " dashed" if status == Status.UNRELEASED else ""
    return (
        f'<span class="chip{dashed}" style="--c:{STATUS_COLOURS[status]}">'
        f"{escape(text)}</span>"
    )


def day_sum(later: str, earlier: str, days: int, unit: str, note: str) -> str:
    """'17.01.2026 − 03.01.2026 = 14 days', with a note under it. Always left to
    right, so the sum reads the same way in Hebrew."""
    return (
        f'<div class="calc"><div class="eq"><span>{escape(later)}</span>'
        f'<span class="op">−</span><span>{escape(earlier)}</span>'
        f'<span class="op">=</span><b>{days}</b><span>{escape(unit)}</span></div>'
        f'<div class="note">{escape(note)}</div></div>'
    )


def day_note(note: str) -> str:
    return f'<div class="calc"><div class="note">{escape(note)}</div></div>'


def rating_stars(rating: int | None, label: str) -> str:
    """Five big stars, the first `rating` of them gold. Text stars, not SVG:
    st.html removes SVG."""
    stars = "".join(
        f'<span class="{"on" if rating and n <= rating else ""}" style="--i:{n}">'
        "★</span>"
        for n in range(1, 6)
    )
    return f'<div class="rate" role="img" aria-label="{escape(label)}">{stars}</div>'


def review_paper(review: str | None, placeholder: str) -> str:
    """The review on lined paper, or a grey hint when there is none."""
    text = (
        escape(review) if review else f'<span class="hint">{escape(placeholder)}</span>'
    )
    return f'<div class="paper">{text}</div>'


def sidebar_brand(tagline: str) -> str:
    """The logo at the top of the menu: a small open book, BookNest, a tagline."""
    return (
        '<div class="brand"><span class="mark" aria-hidden="true"><i></i></span>'
        '<span class="name" dir="ltr">Book<span>Nest</span></span>'
        f"<small>{escape(tagline)}</small></div>"
    )


def sidebar_quote(quote: str, who: str) -> str:
    """The quiet card at the bottom of the menu: a quote and who said it."""
    return (
        f'<figure class="quote"><span aria-hidden="true">✧</span>'
        f"<blockquote>{escape(quote)}</blockquote>"
        f"<figcaption>— {escape(who)}</figcaption></figure>"
    )


def quote_line(quote: str, who: str) -> str:
    """A quote as the small line above a page title, with who said it."""
    return f'<span class="eyebrow qline">{escape(quote)} <b>~ {escape(who)}</b></span>'


SITE_STYLE = """<style>
:root{--card:#fdfefb;--line:#e3e7df;--muted:#78827a;--accent:#285648;--deep:#173f32;
--ink:#203c35;--soft:#eef1e9;--paper:#fbfcf8;--gold:#c7a15d;
--font:'Heebo',Arial,sans-serif}
@keyframes rise{from{opacity:0;transform:translateY(14px)}}
@keyframes fill{from{transform:translateX(-100%)}}
@keyframes grow{from{width:0}}

/* headings: Heebo like the rest of the site, bolder */
.stMain h1,.stMain h2,.stMain h3{font-family:var(--font);color:var(--ink);
 font-weight:600;letter-spacing:-.5px}
.stMain h1{font-size:clamp(30px,3.2vw,36px);line-height:1.2;font-weight:700}
.stMain [data-testid="stCaptionContainer"]{color:var(--muted)}
/* Streamlit's link icon next to every heading: not needed here */
[data-testid="stHeaderActionElements"]{display:none}

/* summary cards (st.metric) and card containers */
.stMain [data-testid="stMetric"]{background:var(--card);
 border-color:var(--line)!important;border-radius:10px;padding:17px 18px;
 animation:rise .5s both}
.stMain [data-testid="stMetricValue"]{font-family:var(--font);color:#29483c}
.stMain [data-testid="stMetricLabel"] p{color:#8b9486;font-size:13px}
/* on the home page the cards are smaller, their words and numbers bigger */
.stMain .st-key-summary [data-testid="stMetricLabel"] p,
.stMain .st-key-tile_series [data-testid="stCaptionContainer"] p{font-size:15px}
.stMain .st-key-summary [data-testid="stMetricValue"]{font-size:34px;line-height:1.1}
.stMain .st-key-summary [data-testid="stMetricDelta"] p,
.stMain .st-key-tile_series [data-testid="stProgress"] p{font-size:15px}
.stMain [data-testid="stVerticalBlock"][class*="st-key-card"],
.stMain [class*="st-key-tile"]{background:var(--card);border:1px solid var(--line);
 border-radius:10px;padding:16px;animation:rise .45s cubic-bezier(.2,.8,.2,1) both;
 transition:transform .25s,box-shadow .25s}
.stMain [class*="st-key-card"]:hover{transform:translateY(-4px);
 box-shadow:0 16px 26px -16px rgba(30,45,43,.35)}
.stMain [data-testid="stVerticalBlockBorderWrapper"]{border-color:var(--line)}

/* buttons: solid green, or soft sage for the rest */
.stMain button[kind="primary"],.stMain button[kind="primaryFormSubmit"]{
 transition:transform .2s,background .2s}
.stMain button[kind="primary"]:hover,.stMain button[kind="primaryFormSubmit"]:hover{
 background:var(--deep);border-color:var(--deep);transform:translateY(-1px)}
.stMain button[kind="secondary"],.stMain button[kind="secondaryFormSubmit"]{
 background:var(--soft);border-color:var(--line);color:var(--ink)}
.stMain button[kind="secondary"]:hover,.stMain button[kind="secondaryFormSubmit"]:hover{
 background:#e1e9dc;border-color:#cfd9c8;color:var(--deep)}
.stMain [data-testid="stPageLink"] a{border-radius:8px}
.stMain [data-testid="stPageLink"] a:hover{background:var(--soft)}

/* fields: white, with a light sage border */
.stMain div:has(>input),.stMain div:has(>textarea),.stMain [data-baseweb="input"],
.stMain [data-baseweb="input"]>div,.stMain [data-baseweb="select"]>div,
.stMain [data-testid="stDateInputField"]{background:#fff}
.stMain [data-baseweb="input"],.stMain [data-baseweb="select"]>div,
.stMain [data-baseweb="textarea"]{border-color:#dce3d3}
.stMain [data-testid="stWidgetLabel"] p{color:#667a5c}

/* progress: a thin sage track */
.stMain [data-testid="stProgressBarTrack"]{background:#e1e8d7;height:6px}
.stMain [data-testid="stProgressBarTrack"]>div{animation:fill 1.1s .3s
 cubic-bezier(.2,.8,.2,1) both}

/* the menu: Codex's sidebar */
[data-testid="stSidebarContent"]{display:flex;flex-direction:column;min-height:100%;
 position:relative;padding-bottom:250px}
[data-testid="stSidebarHeader"]{order:-2;margin-bottom:0}
[data-testid="stSidebarUserContent"]{order:-1;padding-bottom:0;position:static}
[data-testid="stSidebarUserContent"] *:has(>.st-key-side_quote){position:static}
.st-key-side_quote{position:absolute;bottom:12px;inset-inline:16px;width:auto}
.brand{display:grid;grid-template-columns:auto 1fr;column-gap:11px;align-items:center;
 padding:0 8px 18px}
.brand .mark{grid-row:span 2;width:42px;height:44px;border-radius:13px 13px 13px 3px;
 background:#245648;transform:rotate(-5deg);display:grid;place-items:center}
.brand .mark i{width:24px;height:16px;position:relative;display:block;
 border:2px solid #f0e6c6;border-radius:2px 2px 6px 6px;border-top:0}
.brand .mark i::after{content:"";position:absolute;inset:-2px auto 0 50%;width:2px;
 background:#f0e6c6}
.brand .name{font-family:var(--font);font-size:26px;font-weight:700;color:var(--ink);
 letter-spacing:-.8px;line-height:1.05;text-align:start}
.brand .name span{color:#4e7965}
.brand small{font-size:11px;color:#7e8c7e;letter-spacing:.3px}
[data-testid="stNavSectionHeader"]{font-size:11px;color:#8a9389;font-weight:500;
 margin-top:14px}
[data-testid="stSidebarNavLink"]{padding:10px 14px;border-radius:9px;
 margin-bottom:4px;transition:background .2s}
[data-testid="stSidebarNavLink"] span{color:#6d7c71;font-size:14px}
[data-testid="stSidebarNavLink"]:hover{background:#f0f3ed}
[data-testid="stSidebarNavLink"][aria-current="page"]{background:#e9eee5;
 border-inline-start:3px solid #55715b}
[data-testid="stSidebarNavLink"][aria-current="page"] span{color:#224e3e;
 font-weight:600}
[data-testid="stSidebarNavSeparator"]{border-color:var(--line)}
.quote{background:#eef2e9;border-radius:12px;padding:22px 18px 18px;text-align:center;
 margin:20px 4px 10px}
.quote>span{color:var(--gold);font-size:20px}
.quote blockquote{font-size:16px;line-height:1.55;color:var(--ink);margin:6px 0 10px;
 padding:0;border:0}
.quote figcaption{font-size:12px;color:#8a9383}
.qline{font-size:15px}
.qline b{font-weight:500;color:#6f7d72}

/* segmented buttons (language, shelf tabs) as separate pills, like Codex's
   filters. Streamlit joins them with corners rounded for left-to-right only,
   which in Hebrew made each half look cut off */
.stMain [data-testid="stButtonGroup"]>div{gap:4px;overflow:visible;
 padding-inline:2px}
.stMain [data-testid="stButtonGroup"] button{border-radius:7px!important;
 border:1px solid var(--line)!important;background:transparent}
.stMain [data-testid="stButtonGroup"] button:hover{background:#e9eee2}
.stMain [data-testid="stButtonGroup"] button[aria-checked="true"]{
 border-color:var(--accent)!important;background:#e4ece0}
/* the language button: small and quiet, pinned to the top corner of the page
   (left in Hebrew, right in English), level with the menu button and over
   Streamlit's top bar */
.stMain [data-testid="stMainBlockContainer"]{position:relative}
.stMain .st-key-lang{position:absolute;top:14px;inset-inline-end:16px;z-index:999991;
 width:auto}
.stMain .st-key-lang button{min-height:26px;padding:1px 10px;font-size:12px}
.stMain .st-key-lang button p{font-size:12px}

/* the top row: language and "add a book"; on a phone it may take two lines */
.stMain .st-key-top_row{flex-wrap:wrap;row-gap:8px}
.st-key-top_row [data-testid="stPageLink"] a{background:var(--accent);color:#fff;
 padding:6px 16px;border-radius:8px;transition:transform .2s,background .2s}
.st-key-top_row [data-testid="stPageLink"] a:hover{background:var(--deep);
 transform:translateY(-1px)}
.st-key-top_row [data-testid="stPageLink"] a *{color:#fff!important}

/* page and section titles */
.eyebrow{display:block;font-size:12px;color:#839083;letter-spacing:.1px;
 margin-bottom:-6px}
.stMain h1 [data-heading-text]::after{content:" ✧";font-size:.55em;color:var(--gold);
 vertical-align:middle}
.stMain .st-key-journal h1 [data-heading-text]::after{content:none}

/* the home page hero: the illustration with words over its dark side */
.hero{position:relative;border-radius:14px;overflow:hidden;min-height:300px;
 background:#10261f;display:flex;align-items:center;justify-content:flex-start;
 animation:rise .5s both}
.hero img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;
 object-position:30% 50%}
.hero.flip img{transform:scaleX(-1)}
.hero::after{content:"";position:absolute;inset:0;pointer-events:none;
 background:linear-gradient(270deg,rgba(9,28,22,.75),rgba(9,28,22,.25) 50%,
 transparent 70%)}
.hero.flip::after{transform:scaleX(-1)}
.hero .words{position:relative;z-index:1;max-width:min(420px,60%);
 padding:36px 40px 90px;color:#f6f1e3}
.hero .kicker{font-size:12px;color:#e6d6aa}
.hero h2{font-family:var(--font);font-size:clamp(30px,3.4vw,44px);line-height:1.15;
 color:#fffaf0;margin:10px 0 12px;padding:0;font-weight:600;letter-spacing:-.6px}
.hero p{font-size:15px;color:#e3e7dc;margin:0;line-height:1.6}
.stMain .st-key-hero{position:relative;gap:0}
.stMain .st-key-hero_button{position:absolute;bottom:30px;inset-inline-start:40px;
 z-index:2;width:auto;flex-wrap:wrap;gap:10px}
/* "Add a book" beside it: the same ivory, as an outline */
.stMain .st-key-hero_button .st-key-hero_add a{background:transparent;
 border:1px solid #f3ead2}
.stMain .st-key-hero_button .st-key-hero_add a *{color:#f3ead2!important}
.stMain .st-key-hero_button .st-key-hero_add a:hover *{color:#173f32!important}
.stMain .st-key-hero_button button,.stMain .st-key-hero_button a{
 background:#f3ead2;color:#203c35;border:0;border-radius:8px;padding:8px 18px;
 transition:transform .2s,background .2s}
.stMain .st-key-hero_button a *{color:#203c35!important}
.stMain .st-key-hero_button button:hover,.stMain .st-key-hero_button a:hover{
 background:#fffaf0;color:#173f32;transform:translateY(-1px)}

/* the summary cards, each with a soft icon, all the same width */
.stMain .st-key-summary{align-items:stretch}
.stMain .st-key-summary>div{flex:1 1 0;min-width:160px;display:flex;
 flex-direction:column}
/* ...and all the same height, the series card too */
.stMain .st-key-summary>div>div,.stMain .st-key-summary [data-testid="stMetric"],
.stMain .st-key-summary .st-key-tile_series{flex:1 1 auto}
/* Streamlit pads the inside of a bordered metric again: once is enough */
.stMain .st-key-summary [data-testid="stMetric"]>div{padding:0}
.stMain .st-key-summary [data-testid="stMetric"],
.stMain .st-key-summary .st-key-tile_series{position:relative;
 padding:12px 14px;padding-inline-start:64px;min-height:0}
.stMain .st-key-summary [data-testid="stMetric"]::before,
.stMain .st-key-summary .st-key-tile_series::before{position:absolute;
 inset-inline-start:14px;top:14px;width:39px;height:39px;border-radius:10px;
 display:grid;place-items:center;font-size:18px;background:#eef2e9;color:#6f8668}
.stMain .st-key-summary>div:nth-child(1) [data-testid="stMetric"]::before{content:"✓"}
.stMain .st-key-summary>div:nth-child(2) [data-testid="stMetric"]::before{content:"❧";
 background:#eceff6;color:#8994ac}
.stMain .st-key-summary>div:nth-child(3) [data-testid="stMetric"]::before{content:"★";
 background:#f7ede1;color:#b18f53}
.stMain .st-key-summary .st-key-tile_series::before{content:"✦";background:#f4eae4;
 color:#be9177}
/* a narrow card wraps its words and numbers instead of cutting them with "…" */
.stMain [data-testid="stMetric"] :is([data-testid="stMetricLabel"],
 [data-testid="stMetricValue"],[data-testid="stMetricDelta"]),
.stMain [data-testid="stMetric"] :is([data-testid="stMetricLabel"],
 [data-testid="stMetricValue"],[data-testid="stMetricDelta"]) p{
 white-space:normal;overflow:visible;text-overflow:clip}
/* phones: the icon above the words, so the words get the card's whole width */
@media (max-width:640px){
 .stMain .st-key-summary [data-testid="stMetric"],
 .stMain .st-key-summary .st-key-tile_series{padding-inline-start:16px;
  padding-top:62px}
 .stMain .st-key-summary [data-testid="stMetric"]::before,
 .stMain .st-key-summary .st-key-tile_series::before{inset-inline-start:16px;
  top:14px}
}

/* the shelf: status tabs and the cover grid */
.stMain .st-key-shelf_tab button{font-size:13px;padding:4px 12px}
.stMain .st-key-shelf_tab button[aria-checked="true"]{background:#2c5546;
 color:#fff;border-color:#2c5546!important}
.stMain .st-key-shelf_tab button[aria-checked="true"] *{color:#fff}
.stMain .st-key-grid{gap:22px 18px}
.stMain [class*="st-key-book_"]{position:relative;
 animation:rise .45s cubic-bezier(.2,.8,.2,1) both}
.tile h3{font-family:var(--font);font-size:18px;line-height:1.25;margin:12px 0 2px;
 padding:0;color:var(--ink);font-weight:600}
.tile .author{font-size:13px}
.tile .stars{font-size:13px}
.stage{position:relative;height:245px;border-radius:10px;background:#ebece4;
 display:flex;align-items:center;justify-content:center;overflow:hidden}
.stage.s1{background:#e6eae2}.stage.s2{background:#eeebe4}.stage.s3{background:#e8ebe7}
.stage::before{content:"";position:absolute;bottom:21px;left:14%;width:76%;height:20px;
 background:#434c3620;filter:blur(12px);border-radius:50%}
.stage .cover{width:132px;height:196px;font-size:15px;padding:18px 12px 14px 20px;
 font-family:var(--font);box-shadow:-6px 9px 13px #1e2d2b2a,2px 0 0 #aaa38b;
 transition:transform .35s}
.stage .cover small{font-size:11px}
[class*="st-key-book_"]:hover .stage .cover{transform:translateY(-6px) rotate(-2deg)}
.tag{position:absolute;top:11px;inset-inline-start:11px;z-index:1;font-size:11px;
 border-radius:5px;padding:3px 8px;color:var(--c);
 background:color-mix(in srgb,var(--c) 14%,#fbfcf6)}
.tag.dashed{outline:1px dashed color-mix(in srgb,var(--c) 50%,transparent)}
/* the whole tile is the link to the book card; its words show on hover */
.stMain [class*="st-key-book_"] [data-testid="stElementContainer"]:has(
 [data-testid="stPageLink"]){position:static}
.stMain [class*="st-key-book_"] [data-testid="stPageLink"]{position:absolute;
 inset:0;z-index:2}
.stMain [class*="st-key-book_"] [data-testid="stPageLink"] a{position:absolute;
 inset:0;display:flex;align-items:flex-start;justify-content:center;
 padding-top:200px;background:none}
.stMain [class*="st-key-book_"] [data-testid="stPageLink"] a>*{opacity:0;
 background:#fffdf0;color:#244f3c;padding:4px 14px;border-radius:6px;
 transition:opacity .2s}
.stMain [class*="st-key-book_"] [data-testid="stPageLink"] a:hover>*,
.stMain [class*="st-key-book_"] [data-testid="stPageLink"] a:focus-visible>*{opacity:1}

/* the All books list: one row per book, the whole row opens its card */
.stMain .st-key-list{gap:0;border-top:1px solid var(--line)}
.stMain [class*="st-key-row_"]{position:relative;border-bottom:1px solid var(--line);
 transition:background .2s;animation:rise .4s both}
.stMain [class*="st-key-row_"]:hover{background:#fbfcf8}
.brow{display:flex;align-items:center;gap:18px;padding:14px 6px}
.brow .cover.mini{width:46px;height:68px;padding:0;border-radius:2px 4px 4px 2px}
.brow .meta{flex:1;min-width:0}
.brow h3{font-family:var(--font);font-size:19px;line-height:1.25;margin:0;padding:0;
 color:var(--ink);font-weight:600}
.brow .row{font-size:12px;color:var(--muted);margin-top:4px;gap:4px 14px}
.brow .tag{position:static;align-self:center}
.stMain [class*="st-key-row_"] [data-testid="stElementContainer"]:has(
 [data-testid="stPageLink"]){position:static}
.stMain [class*="st-key-row_"] [data-testid="stPageLink"]{position:absolute;inset:0;
 z-index:2}
.stMain [class*="st-key-row_"] [data-testid="stPageLink"] a{position:absolute;inset:0;
 background:none}
.stMain [class*="st-key-row_"] [data-testid="stPageLink"] a>*{opacity:0}
.stMain .st-key-filters{background:var(--card);border:1px solid var(--line);
 border-radius:10px;padding:14px 16px}

/* the add and edit forms: the fields on a white card */
.stMain .st-key-form_card{background:var(--card);border:1px solid var(--line);
 border-radius:12px;padding:22px 24px 8px;margin-bottom:6px}
.stMain .st-key-form_card [data-testid="stWidgetLabel"] p{font-size:13px}

/* series and statistics */
.lead{font-family:var(--font);font-size:clamp(24px,2.4vw,30px);color:var(--ink);
 margin:-6px 0 4px;line-height:1.3}
.stMain [class*="st-key-tile_series_"] h3{margin-bottom:-8px}
.covers{display:flex;justify-content:center;align-items:flex-end;gap:10px;
 background:#ebece4;border-radius:10px;padding:22px 12px 18px;margin:6px 0 2px;
 min-height:150px}
.covers .cover{width:72px;height:108px;font-size:10px;font-family:var(--font);
 box-shadow:-4px 6px 10px #1e2d2b2a,1px 0 0 #aaa38b;transition:transform .3s}
.covers .cover:hover{transform:translateY(-5px) rotate(-2deg)}
.insight{display:flex;gap:16px;align-items:flex-start;background:#eef2e9;
 border:1px solid #dfe7d8;border-radius:12px;padding:18px 22px;margin:4px 0 8px;
 animation:rise .5s both}
.insight>span{flex:none;width:40px;height:40px;border-radius:10px;background:#fdfefb;
 color:var(--gold);display:grid;place-items:center;font-size:20px}
.insight h3{font-family:var(--font);font-size:21px;margin:0 0 4px;padding:0;
 color:var(--ink);font-weight:600}
.insight p{margin:0;color:#5f6d63;font-size:14px}
.stMain [class*="st-key-tile_chart_"] p strong,.stMain .st-key-tile_status p strong{
 font-family:var(--font);font-size:19px;font-weight:600;color:var(--ink)}

/* the reading story: card heads, shares and the monthly chart */
.chead{display:flex;justify-content:space-between;align-items:flex-start;gap:10px;
 margin-bottom:10px}
.chead .eyebrow{margin-bottom:2px}
.chead h3{font-size:21px;margin:0;padding:0;color:var(--ink);font-weight:600}
.badge{flex:none;font-size:12px;background:#e4ece0;color:#4e6d45;border-radius:6px;
 padding:3px 10px}
.hrows.shares .hrow{grid-template-columns:minmax(0,9em) 1fr 2em 3em}
.hrow small{color:var(--muted);font-size:12px;text-align:end}
.months{display:grid;grid-template-columns:repeat(12,1fr);gap:6px;align-items:end;
 margin-top:6px}
.mcol{display:flex;flex-direction:column;align-items:center;gap:4px;font-size:11px;
 color:var(--muted)}
.mcol b{height:16px;color:var(--ink);font-size:12px}
.mbar{width:100%;height:120px;background:#eef2e9;border-radius:4px;display:flex;
 align-items:flex-end;overflow:hidden}
.mbar i{display:block;width:100%;height:var(--p);border-radius:4px;
 background:linear-gradient(#7d9a6f,#4e6d55);animation:rise .8s .2s both}
.stMain .st-key-period{max-width:220px}

/* a real cover image over the drawn one */
.cover,.bigcover{position:relative}
.cover>img,.bigcover>img{position:absolute;inset:0;width:100%;height:100%;
 object-fit:cover;border-radius:inherit;background:transparent}
.stage .cover.has-img{width:136px;height:205px}
.bigcover.has-img{padding:0}

/* a book cover drawn in CSS */
.cover{flex:none;width:78px;height:116px;border-radius:2px 6px 6px 2px;color:#fff;
 background:linear-gradient(90deg,rgba(0,0,0,.3) 0 6px,rgba(255,255,255,.12) 6px 8px,
 transparent 8px),var(--c);font-size:12px;font-weight:700;padding:10px 8px 8px 12px;
 line-height:1.25;display:flex;flex-direction:column;justify-content:space-between;
 box-shadow:2px 4px 8px rgba(0,0,0,.3);overflow:hidden}
.cover.lt{color:var(--ink)}
.cover small{font-weight:400;opacity:.85}
.muted,.author{color:var(--muted);font-size:14px;margin:0}
.row{display:flex;flex-wrap:wrap;gap:6px 10px;align-items:center;font-size:14px}
.chip{display:inline-block;padding:3px 9px;border-radius:5px;font-size:12px;
 font-weight:600;color:var(--c);background:color-mix(in srgb,var(--c) 15%,#fff);
 border:1px solid color-mix(in srgb,var(--c) 25%,transparent)}
.chip.dashed{border-style:dashed}
.stars{color:var(--gold);letter-spacing:1.4px;direction:ltr;unicode-bidi:isolate}

/* bar charts */
.hrows{display:grid;gap:8px;margin-top:6px}
.hrow{display:grid;grid-template-columns:minmax(0,9em) 1fr 2em;gap:10px;
 align-items:center;font-size:14px}
.hrow b{text-align:end;font-variant-numeric:tabular-nums}
.bar{height:8px;border-radius:99px;overflow:hidden;
 background:#e1e8d7}
.bar>i{display:block;height:100%;width:var(--p);background:var(--accent);
 border-radius:inherit;animation:grow 1.1s .3s cubic-bezier(.2,.8,.2,1) both}

/* the book card */
@keyframes float{0%,100%{transform:translateY(0) rotate(-2deg)}
50%{transform:translateY(-8px) rotate(-1deg)}}
@keyframes pop{from{opacity:0;transform:translateY(16px) scale(.9)}}
.stMain .st-key-journal{background:var(--card);border:1px solid var(--line);
 border-radius:16px;
 padding:clamp(18px,3vw,36px)}
.st-key-journal h1{color:var(--ink)}
.photo{background:var(--paper);border:1px solid var(--line);border-radius:20px;
 height:300px;display:grid;place-items:center;overflow:hidden}
.bigcover{width:170px;height:250px;border-radius:3px 10px 10px 3px;color:#fff7e6;
 background:linear-gradient(90deg,rgba(0,0,0,.3) 0 9px,rgba(255,255,255,.15) 9px 11px,
 transparent 11px),var(--c);box-shadow:-6px 9px 13px rgba(30,45,43,.25),2px 0 0 #aaa38b;
 padding:22px 16px 18px 24px;display:flex;flex-direction:column;
 justify-content:space-between;text-align:center;position:relative;
 animation:float 5s ease-in-out infinite}
.bigcover.lt{color:var(--ink)}
.bigcover b{font-size:19px;line-height:1.2}
.bigcover span{font-size:13px;opacity:.85}
.jh{display:flex;align-items:center;justify-content:center;gap:8px;margin:14px 0 8px;
 padding:0;font-size:17px;font-weight:700;color:var(--accent)}
.jh::before,.jh::after{content:"✦";font-size:11px;color:var(--gold)}
.fld{background:var(--paper);border:1px solid var(--line);border-radius:14px;
 padding:9px 16px;
 display:flex;gap:10px;align-items:baseline;justify-content:space-between;
 flex-wrap:wrap;margin-bottom:10px}
.fld .lab{color:var(--accent);font-size:14px;font-weight:700}
.fld .val{font-weight:600;text-align:end}
.calc{background:var(--paper);border:1px solid var(--line);border-radius:14px;
 padding:14px 16px;text-align:center}
.eq{direction:ltr;unicode-bidi:isolate;font-variant-numeric:tabular-nums;font-size:17px;
 display:flex;flex-wrap:wrap;justify-content:center;gap:6px 10px;align-items:baseline}
.eq .op{color:var(--gold);font-weight:800}
.eq b{font-size:30px;color:var(--accent)}
.note{font-size:14px;color:var(--muted);margin-top:4px}
.rate{display:flex;justify-content:center;gap:clamp(4px,1.2vw,12px);direction:ltr}
.rate span{font-size:clamp(40px,6vw,54px);line-height:1;
 color:#dfe3d5}
.rate span.on{color:var(--gold);text-shadow:0 2px 6px rgba(199,161,93,.4);
 display:inline-block;animation:pop .4s both;animation-delay:calc(var(--i) * 90ms)}
.paper{background:repeating-linear-gradient(to bottom,transparent 0 35px,
 var(--line) 35px 36px)
 0 16px/100% calc(100% - 32px) no-repeat,var(--paper);border:1px solid var(--line);
 border-radius:20px;padding:16px 28px;line-height:36px;min-height:calc(36px * 9 + 32px);
 font-size:17px;white-space:pre-wrap}
.paper .hint{color:var(--muted)}

@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;
 transition:none!important}}
/* the cover picker: each cover with the book it belongs to */
.st-key-cover_picker{background:var(--card);
 scroll-margin-top:72px}  /* moved into view below the top bar, title and all */
/* "Add a book": the spot for the cover, empty (dashed) until one is chosen */
.cslot{width:96px;height:144px;border-radius:3px 8px 8px 3px;display:flex;
 flex-direction:column;align-items:center;justify-content:center;gap:4px;
 border:2px dashed #c9d3c4;background:var(--soft);color:var(--muted);
 text-align:center;padding:8px}
.cslot span{font-size:26px;line-height:1;color:#9aa894}
.cslot small{font-size:12px;line-height:1.3}
.cslot.has-img{border:0;padding:0;background:none;
 box-shadow:0 8px 18px rgba(23,63,50,.22)}
.cslot img{width:100%;height:100%;object-fit:cover;border-radius:inherit}
.st-key-add_picker{background:var(--card)}
.pick{margin:0;display:flex;flex-direction:column;align-items:center;gap:6px;
 text-align:center}
.pick img{width:96px;height:144px;object-fit:cover;border-radius:4px;
 box-shadow:0 6px 14px rgba(23,63,50,.18);background:var(--soft)}
.pick figcaption{display:flex;flex-direction:column;gap:2px;font-size:12.5px;
 line-height:1.3;color:var(--ink);max-width:150px}
.pick small{color:var(--muted);font-size:11.5px}

/* the bookcase on the home page: wood around a deep green back, a shelf every
   --row (always three, see bookcase_view.py). Every book stands in a box
   exactly --row high, on the plank. Streamlit's layout wrappers step aside
   (display:contents) so the keyed containers are the flex items */
.stMain .st-key-case{--plank:24px;
 --wood:#6e4b2e;--wood-hi:#94683f;--wood-lo:#4a311d;--back:#173a2f;
 container-type:inline-size;position:relative;border-radius:14px;padding:18px 22px 22px;
 background:linear-gradient(180deg,var(--wood-hi),var(--wood) 40%,var(--wood-lo));
 box-shadow:0 22px 40px -22px rgba(20,35,30,.55),inset 0 1px 0 rgba(255,255,255,.18);
 animation:rise .5s both}
.stMain .st-key-case [data-testid="stLayoutWrapper"]{display:contents}
.stMain .st-key-case_shelves{
 /* books shrink with the case so a full turn of a shelf (7) always fits */
 --cover-w:clamp(56px,calc((100cqw - 300px) / 7),100px);
 --cover-h:calc(var(--cover-w) * 1.5);
 --row:calc(var(--cover-h) + var(--plank) + 38px);
 --top:calc(var(--row) - var(--plank)); /* where a plank starts in each row */
 gap:0;padding:0 14px;min-height:var(--row);
 border-radius:4px;background:
  repeating-linear-gradient(180deg,
   transparent 0 calc(var(--top) - 4px),
   rgba(0,0,0,.35) calc(var(--top) - 4px) var(--top),
   var(--wood-hi) var(--top) calc(var(--top) + 3px),
   var(--wood) calc(var(--top) + 3px) calc(var(--row) - 4px),
   var(--wood-lo) calc(var(--row) - 4px) var(--row)),
  repeating-linear-gradient(180deg,rgba(0,0,0,.45) 0,transparent 26px,
   transparent var(--row)),
  linear-gradient(90deg,rgba(0,0,0,.35),transparent 7%,transparent 93%,
   rgba(0,0,0,.35)),
  repeating-linear-gradient(90deg,rgba(255,255,255,.018) 0 2px,transparent 2px 9px),
  var(--back)}
/* one shelf: the books of this turn, with arrows at the ends when it turns */
.stMain [class*="st-key-case_row_"]{position:relative;height:var(--row);
 flex-wrap:nowrap}
.stMain [class*="st-key-case_strip_"]{flex:1 1 auto;min-width:0;height:var(--row);
 flex-wrap:nowrap;gap:0 6px;padding:0 50px;overflow-x:auto;overflow-y:hidden;
 scrollbar-width:thin;scrollbar-color:rgba(230,214,170,.35) transparent}
.stMain :is([class*="st-key-case_next_"],[class*="st-key-case_prev_"]){
 position:absolute;top:calc(var(--top) / 2 - 4px);z-index:6;width:auto}
.stMain [class*="st-key-case_next_"]{inset-inline-end:2px}
.stMain [class*="st-key-case_prev_"]{inset-inline-start:2px}
.stMain :is([class*="st-key-case_next_"],[class*="st-key-case_prev_"]) button{
 width:38px;height:38px;min-height:38px;padding:0;border:0;border-radius:50%;
 color:#3b2a12;background:linear-gradient(180deg,#f0d9a0,#c9a35c);
 box-shadow:0 3px 8px rgba(0,0,0,.5);transition:transform .2s,filter .2s}
.stMain :is([class*="st-key-case_next_"],[class*="st-key-case_prev_"]) button:hover{
 color:#3b2a12;filter:brightness(1.08);transform:scale(1.07)}
/* the arrow's words stay for screen readers only */
.stMain :is([class*="st-key-case_next_"],[class*="st-key-case_prev_"])
 [data-testid="stMarkdownContainer"]{position:absolute;width:1px;height:1px;
 overflow:hidden;clip-path:inset(50%);white-space:nowrap}
.stMain [class*="st-key-case_row_"]>[data-testid="stElementContainer"]:has(.cturn){
 position:absolute;top:calc(var(--top) + 5px);inset-inline-end:10px;width:auto}
.cturn{font-size:11px;color:#f3ead2;opacity:.85;direction:ltr;unicode-bidi:isolate}
/* one author: their books, the name plate on the shelf, a brass bookend after */
.stMain [class*="st-key-case_author_"]{position:relative;flex:none;width:auto;
 flex-wrap:nowrap;align-items:flex-end;gap:0 10px;padding:0 4px;
 padding-inline-end:26px}
/* the bookend stands apart from the books, drawn by the author's box */
.stMain [class*="st-key-case_author_"]::after{content:"";position:absolute;
 bottom:var(--plank);inset-inline-end:6px;width:12px;height:64px;
 border-radius:3px 3px 0 0;
 background:linear-gradient(90deg,#b8924f,#e2c487 45%,#a07c3c);
 box-shadow:0 2px 4px rgba(0,0,0,.4)}
.stMain [class*="st-key-case_author_"]>[data-testid="stElementContainer"]:has(.plate){
 position:absolute;bottom:3px;left:50%;transform:translateX(-50%);
 width:max-content;pointer-events:none}
.plate{white-space:nowrap;font-size:11px;font-weight:600;letter-spacing:.2px;
 color:#3b2a12;padding:2px 10px;border-radius:3px;
 background:linear-gradient(180deg,#f0d9a0,#c9a35c);
 box-shadow:0 1px 0 rgba(255,255,255,.5) inset,0 1px 2px rgba(0,0,0,.5)}
/* one series: its books touch, under a thin gold line with its name */
.stMain [class*="st-key-case_series_"]{position:relative;flex:none;width:auto;
 flex-wrap:nowrap;align-items:flex-end;gap:0 2px}
.stMain [class*="st-key-case_series_"]>[data-testid="stElementContainer"]:has(.sline){
 position:absolute;top:8px;inset-inline:0;width:auto}
/* a long name on a short series takes two lines rather than being cut */
.sline{position:relative;font-size:11px;line-height:1.2;color:#e6d6aa;
 text-align:center;overflow:hidden;display:-webkit-box;-webkit-box-orient:vertical;
 -webkit-line-clamp:2;border-top:1px solid rgba(230,214,170,.55);padding:3px 4px 0}
.sline::before,.sline::after{content:"";position:absolute;top:0;width:1px;
 height:6px;background:rgba(230,214,170,.55)}
.sline::before{left:0}.sline::after{right:0}
/* a book, or an empty place: a box one shelf high, the cover on the plank */
.stMain [class*="st-key-case_b_"],
.stMain [class*="st-key-case_series_"]>[data-testid="stElementContainer"]:has(.gap){
 position:relative;flex:none;width:var(--cover-w);height:var(--row);
 padding-bottom:var(--plank);display:flex;flex-direction:column;
 justify-content:flex-end}
.sbook{position:relative;width:var(--cover-w);height:var(--cover-h);
 transition:transform .3s cubic-bezier(.2,.8,.2,1)}
.sbook .cover{width:100%;height:100%;font-size:calc(var(--cover-w) * .12);
 box-shadow:-3px 4px 8px rgba(0,0,0,.45)}
.sbook .cover small{font-size:calc(var(--cover-w) * .1)}
.cover.rtl{padding:10px 12px 8px 8px;background:linear-gradient(270deg,
 rgba(0,0,0,.3) 0 6px,rgba(255,255,255,.12) 6px 8px,transparent 8px),var(--c)}
.sbook .num{position:absolute;top:-8px;inset-inline-end:-6px;z-index:2;
 min-width:18px;height:18px;padding:0 4px;border-radius:9px;display:grid;
 place-items:center;font-size:10px;font-weight:700;background:#f3ead2;
 color:#203c35;box-shadow:0 1px 3px rgba(0,0,0,.4);direction:ltr;
 unicode-bidi:isolate}
.sbook.gap .cover{background:transparent;border:1.5px dashed rgba(230,214,170,.45);
 box-shadow:none;color:rgba(230,214,170,.75);align-items:center;
 justify-content:center;text-align:center;font-weight:500;padding:8px}
.stMain [class*="st-key-case_b_"]:hover .sbook{transform:translateY(-10px)}
/* hover: the title, author and stars over the foot of the cover (inside the
   book, so a shelf that scrolls sideways never cuts it) */
.sbook .tip{position:absolute;inset:auto 0 0;z-index:2;padding:16px 6px 7px;
 border-radius:0 0 5px 2px;color:#fffdf3;font-size:11px;line-height:1.3;
 text-align:center;background:linear-gradient(transparent,rgba(12,24,19,.92) 22%);
 opacity:0;transform:translateY(4px);pointer-events:none;
 transition:opacity .2s,transform .2s}
.sbook .tip b{display:block;font-size:12px}
.sbook .tip .stars{display:block;font-size:11px}
.stMain [class*="st-key-case_b_"]:hover .tip{opacity:1;transform:none}
/* the whole book is the link to its card; the link's words stay hidden */
.stMain [class*="st-key-case_b_"] [data-testid="stElementContainer"]:has(
 [data-testid="stPageLink"]){position:absolute;inset:0;z-index:3;width:auto}
.stMain [class*="st-key-case_b_"] [data-testid="stPageLink"],
.stMain [class*="st-key-case_b_"] [data-testid="stPageLink"] a{position:absolute;
 inset:0;background:none}
.stMain [class*="st-key-case_b_"] [data-testid="stPageLink"] a>*{opacity:0}
/* the bookcase head: the title on one side, "All books" on the other */
.stMain .st-key-case_head{justify-content:space-between;flex-wrap:wrap;
 margin-top:10px}
.stMain .st-key-case_head>div{width:auto;flex:1 1 auto}
.stMain .st-key-case_head [data-testid="stPageLink"]{flex:none}
/* below the bookcase: small covers on two cards, each cover a link */
.stMain .st-key-side>div{flex:1 1 0;min-width:240px}
.stMain [class*="st-key-mini_"]{position:relative;transition:transform .25s}
.stMain [class*="st-key-mini_"]:hover{transform:translateY(-4px)}
.stMain [class*="st-key-mini_"] .cover.mini{width:54px;height:80px;font-size:8px;
 padding:6px 5px 5px 9px}
.stMain [class*="st-key-mini_"] [data-testid="stElementContainer"]:has(
 [data-testid="stPageLink"]){position:absolute;inset:0;z-index:2;width:auto}
.stMain [class*="st-key-mini_"] [data-testid="stPageLink"],
.stMain [class*="st-key-mini_"] [data-testid="stPageLink"] a{position:absolute;
 inset:0;background:none}
.stMain [class*="st-key-mini_"] [data-testid="stPageLink"] a>*{opacity:0}
/* the first empty shelf: an empty place with a "+" and an invitation; the
   whole of it is a link to the Add a book page */
.stMain .st-key-case_invite{position:relative;height:var(--row);
 padding-bottom:var(--plank);justify-content:flex-end}
.sinvite{display:flex;align-items:flex-end;gap:14px}
.sinvite .cover b{font-size:calc(var(--cover-w) * .4);font-weight:300;line-height:1}
.sinvite p{margin:0 0 10px;color:#e6d6aa;font-size:14px;line-height:1.5;
 max-width:220px}
.sinvite p span{display:block;margin-top:6px;width:max-content;font-size:13px;
 font-weight:600;color:#3b2a12;padding:4px 12px;border-radius:6px;
 background:linear-gradient(180deg,#f0d9a0,#c9a35c);
 box-shadow:0 2px 6px rgba(0,0,0,.4);transition:filter .2s}
.stMain .st-key-case_invite:hover .sinvite p span{filter:brightness(1.08)}
.stMain .st-key-case_invite:hover .sbook.gap .cover{border-color:rgba(230,214,170,.8);
 color:#f3ead2}
.stMain .st-key-case_invite [data-testid="stElementContainer"]:has(
 [data-testid="stPageLink"]){position:absolute;inset:0;z-index:3;width:auto}
.stMain .st-key-case_invite [data-testid="stPageLink"],
.stMain .st-key-case_invite [data-testid="stPageLink"] a{position:absolute;inset:0;
 background:none}
.stMain .st-key-case_invite [data-testid="stPageLink"] a>*{opacity:0}
/* phones: the smallest books; a shelf also scrolls sideways by finger */
@media (max-width:640px){
 .stMain .st-key-case{padding:16px 10px 18px}
 .stMain .st-key-case_shelves{padding:0 6px}
 .stMain [class*="st-key-case_strip_"]{scrollbar-width:none;padding:0 40px}
 .sbook .cover{padding:7px 6px 6px 8px}
 .sbook .cover.rtl{padding:7px 8px 6px 6px}
}
</style>"""
