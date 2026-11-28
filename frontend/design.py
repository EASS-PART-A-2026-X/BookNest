"""The look of the site: CSS, the bookcase decorations, book covers and bar charts.

Plain strings of HTML and CSS, with no Streamlit and no HTTP, so they are easy to
test. No JavaScript: every movement is a CSS animation, and visitors who asked
their computer for less motion get none (prefers-reduced-motion).
The design follows Codex's handoff (Nov 2026): deep green, gold and ivory, with
Frank Ruhl Libre for headings and Heebo for text.
"""

import random
from dataclasses import dataclass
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

# The gold books: where each one leads, and its spine colour
NAV_BOOKS = {
    "finished": 0,
    "reading": 6,
    "want": 7,
    "series": 1,
    "stats": 4,
}

# One string per shelf, read left to right (right to left in Hebrew):
#   sN  N plain spines        kN  a stack of N lying books   l  a leaning spine
#   p   a cactus in a pot      m   a glowing potion           e  a bookend
#   n:ID  a gold book (a real button), see NAV_BOOKS
SHELVES = (
    "s9 n:finished s5 k5 s5",
    "p k4 s6 n:reading s3 n:want s6",
    "s6 l s5 n:series s4 k6 s3",
    "s5 l m s6 n:stats s6 e",
)


@dataclass(frozen=True)
class NavSlot:
    """Where a gold book (a Streamlit button) stands on a shelf."""

    target: str  # a key of NAV_BOOKS


ShelfPart = str | NavSlot  # decoration HTML, or a gold book


def _lines(colour: int) -> str:
    return "rgba(70,40,20,.42)" if colour in LIGHT else "rgba(255,236,200,.5)"


def _spine(rng: random.Random, extra: str = "") -> str:
    colour = rng.randrange(10)
    width = 17 + rng.randrange(18)
    height = 120 + rng.randrange(73)
    pattern = rng.randrange(6)
    round_top = " r" if rng.random() < 0.3 else ""
    return (
        f'<span class="sp p{pattern}{round_top} {extra}" style="--w:{width}px;'
        f'--h:{height}px;--c:{SPINES[colour]};--ln:{_lines(colour)}"></span>'
    )


def _stack(rng: random.Random, count: int) -> str:
    books = "".join(
        f'<span class="fl" style="--w:{96 + rng.randrange(41)}px;'
        f'--h:{13 + rng.randrange(8)}px;--c:{SPINES[c]};--ln:{_lines(c)}"></span>'
        for c in (rng.randrange(10) for _ in range(count))
    )
    return f'<span class="stack">{books}</span>'


PLANT = (
    '<span class="plant"><span class="pot"></span><span class="cac"></span>'
    '<span class="flower"></span></span>'
)
POTION = (
    '<span class="potion"><span class="neck"></span><span class="glass"></span></span>'
)
BOOKEND = '<span class="bookend"></span>'


def _decor(token: str, rng: random.Random) -> str:
    kind, rest = token[0], token[1:]
    if kind == "s":
        return "".join(_spine(rng, "x" if i % 2 else "") for i in range(int(rest)))
    if kind == "k":
        return _stack(rng, int(rest))
    if kind == "l":
        return _spine(rng, "lean")
    return {"p": PLANT, "m": POTION, "e": BOOKEND}[kind]


def bookcase(seed: int = 11) -> list[list[ShelfPart]]:
    """The four shelves: runs of decoration HTML with the gold books between them.

    The same seed always draws the same bookcase, so it doesn't change between
    visits (and a test can check that)."""
    rng = random.Random(seed)
    shelves: list[list[ShelfPart]] = []
    for spec in SHELVES:
        parts: list[ShelfPart] = []
        run: list[str] = []
        for token in spec.split():
            if token.startswith("n:"):
                if run:
                    parts.append(f'<div class="decor">{"".join(run)}</div>')
                    run = []
                parts.append(NavSlot(token[2:]))
            else:
                run.append(_decor(token, rng))
        if run:
            parts.append(f'<div class="decor">{"".join(run)}</div>')
        shelves.append(parts)
    return shelves


def sparkles(seed: int = 7) -> str:
    """Gold sparkles and drifting motes over the bookcase (decoration only)."""
    rng = random.Random(seed)
    stars = "".join(
        f'<span class="spark" style="top:{rng.randrange(92)}%;'
        f"left:{rng.randrange(96)}%;"
        f"--s:{8 + rng.randrange(11)}px;--t:{2.4 + rng.random() * 2.5:.1f}s;"
        f'--dl:{rng.random() * 3:.1f}s"></span>'
        for _ in range(14)
    )
    motes = "".join(
        f'<span class="mote" style="top:{40 + rng.randrange(56)}%;'
        f"left:{rng.randrange(96)}%;--x:{rng.randrange(-30, 31)}px;"
        f'--t:{5 + rng.random() * 5:.1f}s;--dl:{rng.random() * 6:.1f}s"></span>'
        for _ in range(10)
    )
    return f'<div class="magic">{stars}{motes}</div>'


def cover_colour(book: Book) -> int:
    """A steady spine colour per book, so its cover looks the same every visit."""
    return book.id % len(SPINES)


def book_card(book: Book, status_label: str, series: str, rating: str) -> str:
    """One book on a shelf page: a CSS cover, then title, author, status and more.
    Every text from the user is escaped."""
    colour = cover_colour(book)
    light = " lt" if colour in LIGHT else ""
    title, author = escape(book.title), escape(book.author)
    chip = (
        f'<span class="chip{" dashed" if book.status == Status.UNRELEASED else ""}" '
        f'style="--c:{STATUS_COLOURS[book.status]}">{escape(status_label)}</span>'
    )
    stars = f'<span class="stars">{rating}</span>' if rating else ""
    series_line = f'<p class="muted">{escape(series)}</p>' if series else ""
    return (
        f'<div class="book"><div class="cover{light}" style="--c:{SPINES[colour]}">'
        f"<span>{title}</span><small>{author}</small></div>"
        f'<div class="info"><h3>{title}</h3><p class="author">{author}</p>'
        f'<div class="row">{chip}{stars}</div>{series_line}</div></div>'
    )


def status_chips(items: list[tuple[str, Status]]) -> str:
    """Small labels in a row, e.g. '#1 Finished', coloured by status."""
    chips = "".join(
        f'<span class="chip" style="--c:{STATUS_COLOURS[status]}">{escape(text)}</span>'
        for text, status in items
    )
    return f'<div class="row">{chips}</div>'


def bars(rows: list[tuple[str, int]], empty: str, star_labels: bool = False) -> str:
    """A horizontal bar chart in HTML: one row per (label, count). The longest bar
    is the largest count. In Hebrew the page is right to left, and so are the bars."""
    if not rows:
        return f'<p class="muted">{escape(empty)}</p>'
    top = max(count for _, count in rows) or 1
    label_class = ' class="stars"' if star_labels else ""
    lines = "".join(
        f'<div class="hrow"><span{label_class}>{escape(label)}</span>'
        f'<div class="bar"><i style="--p:{round(count / top * 100)}%"></i></div>'
        f"<b>{count}</b></div>"
        for label, count in rows
    )
    return f'<div class="hrows">{lines}</div>'


# --- the book card (a page from a reading journal) ---


def big_cover(book: Book) -> str:
    """The cover that floats at the top of the book card."""
    colour = cover_colour(book)
    light = " lt" if colour in LIGHT else ""
    return (
        f'<div class="photo"><div class="bigcover{light}" style="--c:{SPINES[colour]}">'
        f"<b>{escape(book.title)}</b><span>✦</span><span>{escape(book.author)}</span>"
        "</div></div>"
    )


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


def sidebar_quote(quote: str, signoff: str) -> str:
    """The quiet card at the bottom of the menu."""
    return (
        f'<div class="quote"><span aria-hidden="true">✧</span><p>{escape(quote)}</p>'
        f"<small>{escape(signoff)}</small></div>"
    )


def nav_style() -> str:
    """Each gold book's spine colour, by the key of its button."""
    rules = "".join(
        f".st-key-nav_{target} button{{--c:{SPINES[colour]};--sd:{i * 1.1:.1f}s}}"
        for i, (target, colour) in enumerate(NAV_BOOKS.items())
    )
    return f"<style>{rules}</style>"


SITE_STYLE = """<style>
:root{--card:#fdfefb;--line:#e3e7df;--muted:#78827a;--accent:#285648;--deep:#173f32;
--ink:#203c35;--soft:#eef1e9;--paper:#fbfcf8;--gold:#c7a15d;--spark:#f6d98f;
--serif:'Frank Ruhl Libre',Georgia,serif;
--frame:#173f32;--back:#235649;--plank:#8a6d3b;--plank-hi:#c7a15d}
@keyframes rise{from{opacity:0;transform:translateY(14px)}}
@keyframes fill{from{transform:translateX(-100%)}}
@keyframes grow{from{width:0}}
@keyframes twinkle{0%,100%{opacity:.15;transform:scale(.5) rotate(0)}
50%{opacity:1;transform:scale(1) rotate(45deg)}}
@keyframes drift{0%{opacity:0;transform:translate(0,0)}15%{opacity:.9}
100%{opacity:0;transform:translate(var(--x),-120px)}}
@keyframes glow{0%,100%{box-shadow:0 0 14px 4px rgba(246,217,143,.45)}
50%{box-shadow:0 0 26px 10px rgba(246,217,143,.8)}}
@keyframes shimmer{0%,70%{transform:translateY(-100%)}100%{transform:translateY(100%)}}

/* headings: Frank Ruhl Libre, like Codex's design */
.stMain h1,.stMain h2,.stMain h3{font-family:var(--serif);color:var(--ink);
 font-weight:600;letter-spacing:-.5px}
.stMain h1{font-size:clamp(30px,3.2vw,36px);line-height:1.2}
.stMain [data-testid="stCaptionContainer"]{color:var(--muted)}

/* summary cards (st.metric) and card containers */
.stMain [data-testid="stMetric"]{background:var(--card);
 border-color:var(--line)!important;border-radius:10px;padding:17px 18px;
 animation:rise .5s both}
.stMain [data-testid="stMetricValue"]{font-family:var(--serif);color:#29483c}
.stMain [data-testid="stMetricLabel"] p{color:#8b9486;font-size:13px}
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
.stMain [data-baseweb="input"]>div,.stMain [data-baseweb="select"]>div{background:#fff}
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
.brand .name{font-family:Georgia,serif;font-size:26px;font-weight:700;color:var(--ink);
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
.quote p{font-family:var(--serif);font-size:18px;line-height:1.55;color:var(--ink);
 margin:6px 0 10px}
.quote small{font-size:11px;color:#8a9383}

/* the top row: language and "add a book" */
.st-key-top_row [data-testid="stPageLink"] a{background:var(--accent);color:#fff;
 padding:6px 16px;border-radius:8px;transition:transform .2s,background .2s}
.st-key-top_row [data-testid="stPageLink"] a:hover{background:var(--deep);
 transform:translateY(-1px)}
.st-key-top_row [data-testid="stPageLink"] a *{color:#fff!important}

/* a book on a shelf page */
.book{display:flex;gap:14px}
.cover{flex:none;width:78px;height:116px;border-radius:2px 6px 6px 2px;color:#fff;
 background:linear-gradient(90deg,rgba(0,0,0,.3) 0 6px,rgba(255,255,255,.12) 6px 8px,
 transparent 8px),var(--c);font-size:12px;font-weight:700;padding:10px 8px 8px 12px;
 line-height:1.25;display:flex;flex-direction:column;justify-content:space-between;
 box-shadow:2px 4px 8px rgba(0,0,0,.3);overflow:hidden}
.cover.lt{color:var(--ink)}
.cover small{font-weight:400;opacity:.85}
.info{display:flex;flex-direction:column;gap:4px;align-items:flex-start}
.info h3{margin:0;padding:0;font-size:18px;line-height:1.25}
.info p{margin:0}
.muted,.author{color:var(--muted);font-size:14px;margin:0}
.author{font-size:15px}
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
.bar{height:14px;border-radius:99px;overflow:hidden;
 background:#e1e8d7}
.bar>i{display:block;height:100%;width:var(--p);background:var(--accent);
 border-radius:inherit;animation:grow 1.1s .3s cubic-bezier(.2,.8,.2,1) both}

/* the bookcase */
.st-key-bookcase{position:relative;background:var(--frame);padding:12px 12px 16px;
 border-radius:6px;gap:0;box-shadow:0 24px 40px -24px rgba(40,20,8,.7)}
.st-key-bookcase [class*="st-key-shelf_"]{height:226px;gap:2px;padding-inline:10px;
 flex-wrap:nowrap;overflow:hidden;
 background:linear-gradient(90deg,rgba(0,0,0,.22),transparent 6%,transparent 94%,
 rgba(0,0,0,.22)),radial-gradient(ellipse at 50% 0%,rgba(255,220,160,.22),
 transparent 65%),var(--back);border-bottom:14px solid var(--plank);
 box-shadow:0 -1px 0 var(--plank-hi) inset}
.st-key-bookcase [class*="st-key-shelf_"]>div{flex:none;width:auto}
.decor{display:flex;align-items:flex-end;gap:2px;height:212px}
.sp{position:relative;flex:none;width:var(--w);height:var(--h);background-color:var(--c);
 border-radius:2px 2px 1px 1px;animation:rise .5s cubic-bezier(.2,.8,.2,1) both}
.sp::after{content:"";position:absolute;inset:0;border-radius:inherit;pointer-events:none;
 background:linear-gradient(90deg,rgba(0,0,0,.22),rgba(255,255,255,.14) 22%,
 transparent 50%,rgba(0,0,0,.25))}
.sp.r{border-radius:7px 7px 1px 1px}
.p0{background:linear-gradient(var(--ln),var(--ln)) 0 12%/100% 3px no-repeat,
 linear-gradient(var(--ln),var(--ln)) 0 88%/100% 3px no-repeat,var(--c)}
.p1{background:repeating-linear-gradient(45deg,transparent 0 5px,var(--ln) 5px 6.5px)
 center/100% 56% no-repeat,var(--c)}
.p2{background:radial-gradient(circle,var(--ln) 1.4px,transparent 1.9px) 0 0/7px 7px,
 var(--c)}
.p3{background:linear-gradient(var(--ln),var(--ln)) 0 8%/100% 2px no-repeat,
 linear-gradient(var(--ln),var(--ln)) 0 92%/100% 2px no-repeat,var(--c)}
.p4{background:repeating-linear-gradient(0deg,transparent 0 7px,var(--ln) 7px 9px)
 center/44% 70% no-repeat,var(--c)}
.p5{background:var(--c)}
.sp.lean{transform:rotate(-9deg);transform-origin:bottom left;margin-inline:14px 6px;
 animation:none}
.stack{display:flex;flex-direction:column;align-items:center;margin-inline:10px;flex:none}
.fl{width:var(--w);height:var(--h);border-radius:2px;
 border-inline-end:5px solid #f3e7d0;
 background:linear-gradient(90deg,var(--ln) 0 3px,transparent 3px calc(100% - 3px),
 var(--ln) calc(100% - 3px)),var(--c);box-shadow:inset 0 -2px 0 rgba(0,0,0,.18)}
.plant{position:relative;width:52px;height:64px;margin-inline:8px;flex:none}
.pot{position:absolute;bottom:0;inset-inline:6px;height:26px;background:#b0533a;
 clip-path:polygon(0 0,100% 0,86% 100%,14% 100%)}
.cac{position:absolute;bottom:22px;inset-inline:14px;height:36px;
 border-radius:12px 12px 4px 4px;
 background:repeating-linear-gradient(90deg,#8fb0b0 0 5px,#7a9e9f 5px 6px)}
.flower{position:absolute;bottom:56px;inset-inline-start:22px;width:9px;height:9px;
 border-radius:50%;background:#e9c6bd}
.potion{position:relative;width:34px;height:58px;margin-inline:10px;flex:none}
.neck{position:absolute;top:0;inset-inline-start:12px;width:10px;height:16px;
 background:rgba(255,255,255,.35);border-radius:2px;box-shadow:0 -3px 0 0 #7a4a2a}
.glass{position:absolute;bottom:0;inset-inline:0;height:42px;border-radius:50%;
 background:radial-gradient(circle at 40% 60%,#ffe9a8,#e0a440 60%,#b8741e);
 animation:glow 3s ease-in-out infinite}
.bookend{width:20px;height:110px;background:#c48f3c;flex:none;margin-inline:6px;
 clip-path:polygon(0 0,100% 28%,100% 100%,0 100%)}

/* the gold books: real buttons dressed as books */
.st-key-bookcase [class*="st-key-nav_"] button{width:52px;height:198px;padding:22px 0;
 position:relative;overflow:hidden;border:0;border-radius:4px 4px 1px 1px;color:#2b1a0c;
 background:linear-gradient(var(--gold),var(--gold)) 0 7%/100% 4px no-repeat,
 linear-gradient(var(--gold),var(--gold)) 0 93%/100% 4px no-repeat,var(--c);
 transition:transform .3s cubic-bezier(.2,.9,.3,1.25),box-shadow .3s,filter .3s;
 animation:rise .5s both}
.st-key-bookcase [class*="st-key-nav_"] button p{writing-mode:vertical-rl;
 font-weight:800;font-size:15px;white-space:nowrap;background:var(--gold);
 padding:8px 3px;border-radius:3px}
.st-key-bookcase [class*="st-key-nav_"] button::before{content:"";position:absolute;
 inset:-40% -60%;pointer-events:none;transform:translateY(-100%);
 background:linear-gradient(115deg,transparent 40%,rgba(255,240,200,.55) 50%,
 transparent 60%);
 animation:shimmer 6s ease-in-out infinite;animation-delay:var(--sd,0s)}
.st-key-bookcase [class*="st-key-nav_"] button:hover,
.st-key-bookcase [class*="st-key-nav_"] button:focus-visible{
 transform:translateY(-22px) scale(1.05) rotate(-1.5deg);filter:brightness(1.1);
 box-shadow:0 0 22px 4px rgba(246,217,143,.75),0 24px 20px -12px rgba(0,0,0,.6)}
.st-key-bookcase [class*="st-key-nav_"] button:focus-visible{outline:3px solid #fff7e6}
.st-key-bookcase [class*="st-key-shelf_"]:has(button:hover){overflow:visible}

/* the magic over the bookcase */
.st-key-sparkles{position:absolute;inset:0;pointer-events:none;z-index:6}
.st-key-sparkles div{position:absolute;inset:0}
.spark{position:absolute;width:var(--s);height:var(--s);background:var(--spark);
 clip-path:polygon(50% 0,61% 39%,100% 50%,61% 61%,50% 100%,39% 61%,0 50%,39% 39%);
 animation:twinkle var(--t) ease-in-out infinite;animation-delay:var(--dl);
 filter:drop-shadow(0 0 4px rgba(246,217,143,.9))}
.mote{position:absolute;width:4px;height:4px;border-radius:50%;background:var(--spark);
 box-shadow:0 0 6px 2px rgba(246,217,143,.7);opacity:0;
 animation:drift var(--t) linear infinite;animation-delay:var(--dl)}

/* the book card */
@keyframes float{0%,100%{transform:translateY(0) rotate(-2deg)}
50%{transform:translateY(-8px) rotate(-1deg)}}
@keyframes pop{from{opacity:0;transform:translateY(16px) scale(.9)}}
.stMain .st-key-journal{background:var(--soft);border-radius:16px;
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

@media (max-width:600px){.sp.x,.stack,.plant,.bookend{display:none}}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;
 transition:none!important}.mote{display:none}.spark{opacity:.7}}
</style>"""
