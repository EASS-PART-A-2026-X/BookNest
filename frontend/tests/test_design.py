# Testing strategy for design.py (plain HTML and CSS strings, no Streamlit).
#   tiles:    user text is escaped | unreleased is dashed | no script anywhere
#   hero:     words escaped, headline split at "\\n" | mirrored only in English
#   sidebar:  brand and quote escaped
#   bars:     the largest count is the full bar | empty -> the "none" text
#             | labels escaped
#   journal:  stars: the first N gold | review escaped, a hint when none
#             | field values escaped, except HTML this module made
#   bookcase: a shelf book escapes the user's words, shows its number and stars
#             only when it has them | a Hebrew book has its spine on the right
#             | the gap, series line, author plate and invitation are escaped
import re

from api import Book, Status
from design import (
    author_plate,
    bars,
    book_tile,
    card_head,
    chip,
    cover,
    eyebrow,
    hero,
    journal_fields,
    month_chart,
    quote_line,
    rating_stars,
    review_paper,
    series_line,
    shelf_book,
    shelf_gap,
    shelf_invite,
    sidebar_brand,
    sidebar_quote,
)
from tests.conftest import book_json


def book(book_id, **fields):
    return Book.model_validate(book_json(book_id, **fields))


def test_no_script_in_any_html():
    html = book_tile(book(1), "Finished", "★") + hero("k", "a\nb", "c", flip=False)
    html += sidebar_brand("t") + sidebar_quote("q", "s") + eyebrow("e")
    html += shelf_book(book(2), "1", "★") + shelf_gap("3", "x")
    html += series_line("s") + author_plate("a")

    assert "<script" not in html.lower()


def test_book_tile_escapes_what_the_user_typed():
    tile = book_tile(book(1, title="<b>Dune</b>", author="A & B"), "S <1>", "★")

    assert "<b>Dune</b>" not in tile
    assert "&lt;b&gt;Dune&lt;/b&gt;" in tile
    assert "A &amp; B" in tile and "S &lt;1&gt;" in tile


def test_unreleased_tag_is_dashed():
    assert "tag dashed" in book_tile(book(1, status="unreleased"), "x", "")
    assert "tag dashed" not in book_tile(book(1), "x", "")


def test_unrated_tile_has_no_stars():
    assert 'class="stars"' not in book_tile(book(1), "x", "")
    assert 'class="stars"' in book_tile(book(1), "x", "★★★")


def test_hero_splits_the_headline_and_escapes_the_words():
    html = hero("<k>", "One more page.\nOne <more> world.", "b & c", flip=False)

    assert "One more page.<br>One &lt;more&gt; world." in html
    assert "&lt;k&gt;" in html and "b &amp; c" in html


def test_hero_is_mirrored_only_in_english():
    assert 'class="hero flip"' in hero("k", "h", "b", flip=True)
    assert 'class="hero"' in hero("k", "h", "b", flip=False)


def test_sidebar_texts_are_escaped():
    assert "&lt;x&gt;" in sidebar_brand("<x>")
    quote = sidebar_quote("a < b", "c & d")
    assert "a &lt; b" in quote and "c &amp; d" in quote


def test_bars_scale_to_the_largest_count():
    chart = bars([("Fantasy", 4), ("Thriller", 1)], "None yet")

    assert re.findall(r"--p:(\d+)%", chart) == ["100", "25"]
    assert "<b>4</b>" in chart and "<b>1</b>" in chart


def test_bars_with_nothing_say_so():
    assert "None yet" in bars([], "None yet")
    assert "hrow" not in bars([], "None yet")


def test_bars_escape_labels_and_survive_all_zeros():
    chart = bars([("<i>x</i>", 0)], "none")

    assert "&lt;i&gt;x&lt;/i&gt;" in chart
    assert "--p:0%" in chart


def test_rating_stars_lights_the_first_ones():
    assert rating_stars(3, "3 of 5").count('class="on"') == 3
    assert rating_stars(None, "Not rated").count('class="on"') == 0


def test_review_is_escaped_or_a_hint():
    assert "&lt;script&gt;" in review_paper("<script>", "hint")
    assert 'class="hint">No review' in review_paper(None, "No review")


def test_journal_fields_escape_values_but_keep_chips():
    html = journal_fields(
        [("Title", "<b>Dune</b>"), ("Status", chip("Reading", Status.READING))],
        raw=("Status",),
    )

    assert "&lt;b&gt;Dune" in html
    assert '<span class="chip"' in html


def test_bars_with_a_total_show_each_share():
    chart = bars([("Fantasy", 3), ("Thriller", 1)], "none", total=4)

    assert "<small>75%</small>" in chart and "<small>25%</small>" in chart
    assert "<small>" not in bars([("Fantasy", 3)], "none")


def test_month_chart_has_twelve_columns_scaled_to_the_busiest():
    counts = [2, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0]
    chart = month_chart(counts, [str(m) for m in range(1, 13)])

    assert chart.count('class="mcol"') == 12
    assert re.findall(r"--p:(\d+)%", chart)[:2] == ["100", "0"]
    assert "<b>2</b>" in chart and "<b></b>" in chart  # an empty month: no number


def test_card_head_escapes_and_shows_a_badge_only_when_given():
    head = card_head("<e>", "A & B", "2 books")

    assert "&lt;e&gt;" in head and "A &amp; B" in head
    assert 'class="badge"' in head
    assert 'class="badge"' not in card_head("e", "t")


def test_a_cover_link_shows_the_image_over_the_drawn_cover():
    html = cover(book(1, cover_url="https://covers.openlibrary.org/b/id/9-L.jpg"), "c")

    assert 'src="https://covers.openlibrary.org/b/id/9-L.jpg"' in html
    assert "has-img" in html and 'referrerpolicy="no-referrer"' in html


def test_no_link_or_a_strange_one_draws_the_cover_only():
    assert "<img" not in cover(book(1), "c")
    assert "<img" not in cover(book(1, cover_url="javascript:alert(1)"), "c")


def test_a_cover_link_is_escaped():
    html = cover(book(1, cover_url='https://x.com/a.jpg"onerror="x'), "c")

    assert '"onerror="' not in html and "&quot;onerror=&quot;" in html


def test_quotes_show_who_said_them_and_are_escaped():
    card = sidebar_quote("Books <are> doors.", "A & B")
    line = quote_line("Read <more>.", "C & D")

    assert "Books &lt;are&gt; doors." in card and "— A &amp; B" in card
    assert "Read &lt;more&gt;." in line and "~ C &amp; D" in line


def test_shelf_book_escapes_what_the_user_typed():
    html = shelf_book(book(1, title="<b>Bold</b>", author="A & B"), "2", "★★★★☆")

    assert "&lt;b&gt;Bold&lt;/b&gt;" in html and "<b>Bold</b>" not in html
    assert "A &amp; B" in html
    assert '<span class="num">2</span>' in html
    assert '<span class="stars">★★★★☆</span>' in html


def test_shelf_book_without_number_or_rating_shows_neither():
    html = shelf_book(book(1), "", "")

    assert 'class="num"' not in html and 'class="stars"' not in html


def test_a_hebrew_book_has_its_spine_on_the_right():
    assert 'class="cover rtl' in shelf_book(book(1, language="he"), "", "")
    assert 'class="cover rtl' not in shelf_book(book(1), "", "")


def test_gap_series_line_and_plate_are_escaped():
    assert "3–4" in shelf_gap("3–4", "Not read yet")
    assert "&lt;i&gt;" in shelf_gap("1", "<i>")
    assert (
        series_line("<i>Saga</i>") == '<div class="sline">&lt;i&gt;Saga&lt;/i&gt;</div>'
    )
    assert author_plate("A & B") == '<span class="plate">A &amp; B</span>'


def test_the_invitation_is_escaped():
    html = shelf_invite("<i>Room</i>", "Add & go")

    assert "&lt;i&gt;Room&lt;/i&gt;" in html and "Add &amp; go" in html
