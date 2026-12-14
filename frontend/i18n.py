"""Every word the site shows, in Hebrew and English. No Streamlit and no HTTP here.

To add a text: add one key with both languages; test_i18n.py fails if one is missing.
"""

from typing import Literal

from api import Status

Lang = Literal["he", "en"]
LANGUAGES: tuple[Lang, ...] = ("he", "en")  # the first is the default
DEFAULT_LANG: Lang = "he"
LANGUAGE_NAMES: dict[Lang, str] = {"he": "עברית", "en": "English"}

# Hebrew is read right to left. Injected only on Hebrew pages.
# The table is drawn on a canvas that does not flip, so it stays left to right
# and the page puts its columns in reverse order instead.
RTL_STYLE = """<style>
.stMain, .stSidebar { direction: rtl; }
/* Lists, calendars, tooltips and windows open outside the app, in holders
   right under the page body: right to left too */
body > div:not(#root), body > div:not(#root) * { direction: rtl; }
/* The calendar's month arrows point outward: previous on the right */
[data-testid="stDateInputCalendar"] button[slot] svg { transform: scaleX(-1); }
/* A web address reads left to right, also in Hebrew */
.stMain [class*="cover_url"] input { direction: ltr; text-align: left; }
/* ...but while it is empty, its Hebrew hint reads right to left */
.stMain [class*="cover_url"] input:placeholder-shown {
  direction: rtl; text-align: right; }
/* Streamlit's English "Press Enter to apply" sits on the right edge of a field,
   over the start of Hebrew text: not shown in Hebrew */
.stMain [data-testid="InputInstructions"] { display: none; }
/* The menu stands on the right, as in a Hebrew book */
[data-testid="stAppViewContainer"] { flex-direction: row-reverse; }
[data-testid="stSidebar"] { border-left: 1px solid #e3e7df; border-right: 0; }
/* Streamlit hides a closed menu by moving it left, which on the right side
   leaves it over the page (phones): hide it instead */
[data-testid="stSidebar"][data-collapsed="true"] { visibility: hidden; }
.stMain [data-testid="stDataFrame"] { direction: ltr; }
/* Streamlit aligns text left by itself: in Hebrew it starts on the right,
   on the page, in the menu and in windows */
.stMain [data-testid="stMarkdownContainer"],
.stMain [data-testid="stCaptionContainer"],
.stSidebar [data-testid="stMarkdownContainer"],
body > div:not(#root) [data-testid="stMarkdownContainer"],
body > div:not(#root) [data-testid="stCaptionContainer"] { text-align: start; }
/* Lists too: in an error box Streamlit aligns them left, so the bullet stood
   on the right and the words on the far left */
.stMain li, body > div:not(#root) li { text-align: start; }
.stMain [data-testid="stProgressBarTrack"] { transform: scaleX(-1); }
</style>"""

TEXTS: dict[str, dict[Lang, str]] = {
    "language.label": {"he": "שפה", "en": "Language"},
    "nav.library": {"he": "כל הספרים", "en": "All books"},
    "library.title": {"he": "כל הספרים", "en": "All books"},
    "library.loading": {
        "he": "טוען את הספרים שלך… (אם השרת ישן, זה יכול לקחת עד דקה)",
        "en": "Loading your books… (if the server is asleep, this can take a minute)",
    },
    "library.refresh": {"he": "רענון", "en": "Refresh"},
    "error.unavailable.title": {
        "he": "אין חיבור לשרת של BookNest",
        "en": "Can't reach the BookNest server",
    },
    "error.unavailable.body": {
        "he": "אין תשובה מ-{url}. אחרי זמן בלי ביקורים השרת נרדם, וההתעוררות "
        "לוקחת עד דקה: חכו רגע ולחצו **רענון**. מריצים את האתר בעצמכם? "
        "בדקו שהשרת (backend) פועל.",
        "en": "No reply from {url}. After a quiet spell the server sleeps and needs "
        "up to a minute to wake up: wait a moment, then press **Refresh**. "
        "Running it yourself? Check that the backend is running.",
    },
    "error.waking.title": {
        "he": "השרת עוד מתעורר",
        "en": "The server is still waking up",
    },
    "error.waking.body": {
        "he": "אחרי זמן בלי ביקורים השרת נרדם, וחיכינו לו יותר מדקה. בדרך כלל "
        "הוא כבר כמעט מוכן: לחצו **רענון**.",
        "en": "After a quiet spell the server sleeps, and we waited for it over a "
        "minute. It is usually almost ready by now: press **Refresh**.",
    },
    "error.bug.title": {"he": "תקלה בשרת", "en": "The server hit an error"},
    "error.bug.body": {
        "he": "השרת נתקל בשגיאה ולא השלים את הבקשה. נסו שוב בעוד רגע; אם זה "
        "חוזר, זה באג, והפרטים בלוג של השרת.",
        "en": "The server ran into an error and did not finish the request. Try "
        "again in a moment; if it keeps happening, it is a bug, and the details "
        "are in the backend log.",
    },
    "error.server.title": {
        "he": "משהו השתבש בשרת",
        "en": "Something went wrong on the server",
    },
    "error.server.body": {
        "he": "השרת שלח תשובה שהעמוד לא יכול להשתמש בה. נסו **רענון** בעוד רגע; "
        "אם זה חוזר, בדקו את הלוג של השרת.",
        "en": "The server sent an answer this page could not use. Try **Refresh** "
        "in a moment; if it keeps happening, check the backend log.",
    },
    "empty.title": {"he": "אין עדיין ספרים", "en": "No books yet"},
    "empty.body": {
        "he": "הספרייה ריקה. הוסיפו את הספר הראשון. (מריצים בעצמכם? "
        "`SEED_DEMO_DATA=1` בשרת מוסיף שישה ספרי דוגמה.)",
        "en": "Your library is empty. Add your first book. (Running it yourself? "
        "Start the backend with `SEED_DEMO_DATA=1` for six demo books.)",
    },
    "filter.search": {"he": "חיפוש", "en": "Search"},
    "filter.search.placeholder": {
        "he": "שם הספר, הסופר או הסדרה",
        "en": "Title, author or series",
    },
    "filter.status": {"he": "סטטוס", "en": "Status"},
    "filter.count": {
        "he": "מוצגים {shown} מתוך {total} ספרים",
        "en": "Showing {shown} of {total} books",
    },
    "nomatch.title": {"he": "אין תוצאות", "en": "No matches"},
    "nomatch.body": {
        "he": "אף ספר לא מתאים לחיפוש ולסטטוס. נקו את תיבת החיפוש או את כפתורי "
        "הסטטוס כדי לראות את כל הספרים.",
        "en": "No book matches this search and status. Clear the search box or the "
        "status buttons to see every book.",
    },
    "column.title": {"he": "שם הספר", "en": "Title"},
    "column.author": {"he": "סופר", "en": "Author"},
    "column.status": {"he": "סטטוס", "en": "Status"},
    "column.rating": {"he": "דירוג", "en": "Rating"},
    "column.series": {"he": "סדרה", "en": "Series"},
    "column.finished": {"he": "סיום", "en": "Finished"},
    "date.format": {"he": "DD/MM/YYYY", "en": "D MMM YYYY"},
    "empty.add": {"he": "הוספת הספר הראשון", "en": "Add your first book"},
    # --- navigation ---
    "nav.add": {"he": "הוספת ספר", "en": "Add a book"},
    "nav.edit": {"he": "עריכת ספר", "en": "Edit a book"},
    "nav.series": {"he": "הסדרות שלי", "en": "My series"},
    "nav.stats": {"he": "סיפור הקריאה שלי", "en": "My reading story"},
    # --- the sidebar ---
    "nav.section.world": {"he": "העולם שלך, בין הדפים", "en": "Your world, in pages"},
    "nav.section.more": {"he": "עוד קצת קסם", "en": "A little more magic"},
    "brand.tagline": {"he": "לכל ספר יש כאן מקום", "en": "A place for every book"},
    # --- series ---
    "series.title": {"he": "הסדרות שלי", "en": "My series"},
    "series.eyebrow": {
        "he": "המסע שלך בין העולמות",
        "en": "Your journey between worlds",
    },
    "series.lead": {
        "he": "תמיד יש לאן להמשיך.",
        "en": "There is always somewhere to go next.",
    },
    "series.by": {
        "he": "{author} · {count} ספרים באוסף",
        "en": "{author} · {count} books in your library",
    },
    "series.progress": {
        "he": "נקראו {read} מתוך {known}",
        "en": "{read} of {known} read",
    },
    "series.next": {"he": "הבא בתור: **{title}**", "en": "Next up: **{title}**"},
    "series.done": {"he": "כל הספרים בסדרה נקראו", "en": "Every book read"},
    "series.missing": {
        "he": "חסרים בספרייה: {positions}",
        "en": "Not in your library yet: {positions}",
    },
    "series.position": {"he": "ספר {n}", "en": "book {n}"},
    "series.upcoming": {"he": "עוד לא יצאו: {count}", "en": "Not out yet: {count}"},
    "series.books": {"he": "הספרים בסדרה", "en": "The books"},
    "series.empty.title": {"he": "אין עדיין סדרות", "en": "No series yet"},
    "series.empty.body": {
        "he": "כשמוסיפים או עורכים ספר, אפשר לרשום לו סדרה ומקום בה, והסדרה "
        "תופיע כאן עם ההתקדמות שלה.",
        "en": "When you add or edit a book, give it a series and its number in "
        "it, and the series shows up here with your progress.",
    },
    # --- statistics ---
    # --- home: the hero, the summary cards and the shelf ---
    "nav.home": {"he": "הספרייה שלי", "en": "My library"},
    "home.title": {"he": "הספרייה שלי", "en": "My library"},
    "hero.kicker": {
        "he": "המקום שבו העולם עושה הפסקה",
        "en": "Where the world takes a break",
    },
    "hero.headline": {
        "he": "עוד עמוד.\nעוד עולם שלם.",
        "en": "One more page.\nOne more world.",
    },
    "hero.body": {
        "he": "כל הספרים שאהבת, המחשבות ששמרת והסיפורים שעוד מחכים רק לך.",
        "en": "Every book you loved, every thought you kept, and the stories "
        "still waiting just for you.",
    },
    "hero.button": {"he": "חוזרים לסיפור שלי", "en": "Back to my story"},
    "home.read_total": {"he": "בסך הכול: {n}", "en": "In all: {n}"},
    "home.series": {"he": "סדרה פעילה", "en": "Active series"},
    "home.series.none": {"he": "אין סדרה באמצע", "en": "No series in progress"},
    "home.empty": {
        "he": "המדף עוד ריק. כשתוסיפו ספר, הוא יופיע כאן.",
        "en": "The shelf is still empty. Add a book and it appears here.",
    },
    "shelf.eyebrow": {
        "he": "אוסף של עולמות, כולם שלך",
        "en": "A collection of worlds, all yours",
    },
    "shelf.title": {"he": "על המדף שלך", "en": "On your shelf"},
    "shelf.count": {"he": "{count} ספרים", "en": "{count} books"},
    "shelf.label": {"he": "מדף", "en": "Shelf"},
    "shelf.tab": {"he": "{name} {count}", "en": "{name} {count}"},
    "shelf.all": {"he": "הכול", "en": "All"},
    "shelf.finished": {"he": "קראתי", "en": "Read"},
    "shelf.reading": {"he": "בקריאה", "en": "Reading"},
    "shelf.want": {"he": "רוצה לקרוא", "en": "Want to read"},
    "sort.label": {"he": "סדר המדף", "en": "Shelf order"},
    "sort.added": {"he": "נוספו לאחרונה", "en": "Recently added"},
    "sort.title": {"he": "לפי שם", "en": "By title"},
    "sort.rating": {"he": "לפי דירוג", "en": "By rating"},
    "shelf.back": {"he": "חזרה לספרייה", "en": "Back to my library"},
    "add.eyebrow": {"he": "עוד עולם נכנס למדף", "en": "Another world joins the shelf"},
    "edit.eyebrow": {
        "he": "לדייק, לשנות, להוסיף מחשבה",
        "en": "Refine, change, add a thought",
    },
    "shelf.empty.title": {"he": "אין כאן ספרים כרגע", "en": "No books here yet"},
    "shelf.empty.body": {
        "he": "כשתוסיפו ספר עם הסטטוס הזה, הוא יופיע במדף.",
        "en": "Add a book with this status and it appears on this shelf.",
    },
    # --- the book card ---
    "shelf.open": {"he": "לכרטיס הספר", "en": "Open the book card"},
    "case.gap": {"he": "עוד לא נקרא", "en": "Not read yet"},
    "case.eyebrow": {"he": "כל מה שכבר קראתי", "en": "Everything I've read"},
    "case.title": {"he": "על המדפים", "en": "On the shelves"},
    "case.count": {
        "he": "ספרים על המדפים: {count} · כל סופר בפינה שלו, וספרי סדרה לפי הסדר",
        "en": "Books on the shelves: {count} · each author in a corner of their "
        "own, each series in order",
    },
    "case.empty": {
        "he": "ספרים שסיימת לקרוא יעמדו כאן.",
        "en": "Books you finish will stand here.",
    },
    "case.all": {"he": "לכל הספרים", "en": "All books"},
    "case.invite": {
        "he": "המדף הזה מחכה לספרים הבאים שלך",
        "en": "This shelf is waiting for your next books",
    },
    "case.next": {"he": "להמשך המדף", "en": "More on this shelf"},
    "case.prev": {"he": "אחורה במדף", "en": "Back along this shelf"},
    "side.reading": {"he": "בקריאה עכשיו", "en": "Reading now"},
    "side.reading.none": {"he": "אין ספר בקריאה כרגע", "en": "Nothing being read"},
    "side.want": {"he": "רוצה לקרוא · {count}", "en": "Want to read · {count}"},
    "side.want.none": {"he": "הרשימה ריקה", "en": "The list is empty"},
    "book.kicker": {"he": "כרטיס ספר", "en": "Book card"},
    "book.back": {"he": "חזרה למדף", "en": "Back to the shelf"},
    "book.edit_all": {"he": "עריכת הספר", "en": "Edit the book"},
    "book.about": {"he": "על הספר", "en": "About the book"},
    "book.time": {"he": "כמה זמן לקח לי", "en": "How long it took me"},
    "book.days": {"he": "ימים", "en": "days"},
    "book.weeks": {"he": "בערך {weeks} שבועות", "en": "about {weeks} weeks"},
    "book.so_far": {
        "he": "עדיין בקריאה: היום פחות יום ההתחלה",
        "en": "Still reading: today minus the start day",
    },
    "book.no_start": {
        "he": "חסר תאריך התחלה או סיום, אז אין מה לחשב.",
        "en": "A start or finish date is missing, so there is nothing to work out.",
    },
    "book.not_yet": {
        "he": "החישוב יופיע כשהספר יתחיל וייגמר.",
        "en": "This appears once the book is started and finished.",
    },
    "book.rated": {"he": "{n} מתוך 5", "en": "{n} of 5"},
    "book.no_rating": {"he": "עוד לא דורג", "en": "Not rated yet"},
    "book.no_review": {
        "he": "עוד אין ביקורת. אחרי הסיום אפשר לכתוב כאן מה חשבתם.",
        "en": "No review yet. When you finish, write what you thought here.",
    },
    "book.start": {"he": "התחלתי לקרוא", "en": "Start reading"},
    "book.finish": {"he": "סיימתי את הספר!", "en": "I finished it!"},
    "book.edit": {"he": "עריכת דירוג וביקורת", "en": "Edit rating and review"},
    "book.missing.title": {"he": "הספר לא נמצא", "en": "Book not found"},
    "book.missing.body": {
        "he": "אולי הוא נמחק, או שהקישור שגוי.",
        "en": "It may have been deleted, or the link is wrong.",
    },
    # --- the quick windows ---
    "quick.start.button": {"he": "התחלתי ספר חדש", "en": "I started a new book"},
    "quick.start.title": {"he": "התחלתי ספר חדש", "en": "I started a new book"},
    "quick.start.sub": {
        "he": "הספר יעלה למדף 'בקריאה עכשיו', עם תאריך ההתחלה של היום.",
        "en": "It goes on the 'Reading now' shelf, started today.",
    },
    "quick.need": {
        "he": "צריך למלא שם ספר וסופר.",
        "en": "Fill in the title and the author.",
    },
    "quick.finish.title": {"he": "איך היה '{title}'?", "en": "How was '{title}'?"},
    "quick.finish.sub": {
        "he": "דרגו את הספר וכתבו כמה מילים. הביקורת לא חובה.",
        "en": "Rate it and write a few words. The review is optional.",
    },
    "quick.review.placeholder": {
        "he": "מה אהבתם? מה פחות?",
        "en": "What did you like? What less?",
    },
    "quick.need_stars": {
        "he": "בחרו כמה כוכבים לפני השמירה.",
        "en": "Pick some stars before saving.",
    },
    "quick.save": {"he": "שמירה", "en": "Save"},
    "quick.save_finish": {"he": "שמירה וחגיגה", "en": "Save and celebrate"},
    "quick.cancel": {"he": "ביטול", "en": "Cancel"},
    "quick.started": {
        "he": "'{title}' עלה למדף 'בקריאה עכשיו'",
        "en": "'{title}' is on the 'Reading now' shelf",
    },
    "quick.finished": {
        "he": "כל הכבוד! '{title}' עבר למדף 'ספרים שקראתי'",
        "en": "Well done! '{title}' moved to 'Books I read'",
    },
    "stats.title": {"he": "סיפור הקריאה שלי", "en": "My reading story"},
    "stats.eyebrow": {
        "he": "מה אוהבים, כמה קוראים, ואיך זה מרגיש",
        "en": "What you love, how much you read, and how it feels",
    },
    "stats.lead": {
        "he": "מכירים אותך בין הדפים.",
        "en": "Getting to know you, page by page.",
    },
    "stats.period": {"he": "מבט על התקופה", "en": "Period"},
    "stats.period.all": {"he": "כל השנים", "en": "All years"},
    "stats.genre.eyebrow": {
        "he": "העולמות שמושכים אותך",
        "en": "The worlds that pull you in",
    },
    "stats.genre.title": {
        "he": "איזה ז'אנר קראת הכי הרבה?",
        "en": "Which genre did you read most?",
    },
    "stats.genre.note": {
        "he": "כל ספר נספר בז'אנר אחד. אפשר לשנות ז'אנר בעריכת הספר.",
        "en": "Each book counts in one genre. You can change it by editing the book.",
    },
    "stats.author.eyebrow": {
        "he": "שמות שכיף לחזור אליהם",
        "en": "Names worth coming back to",
    },
    "stats.author.title": {
        "he": "הסופרים שקראת הכי הרבה",
        "en": "The authors you read most",
    },
    "stats.author.note": {
        "he": "לפי מספר הספרים שסיימת.",
        "en": "By the number of books you finished.",
    },
    "stats.pace.eyebrow": {
        "he": "עוד סיפור קטן בכל חודש",
        "en": "A small story every month",
    },
    "stats.pace.title": {
        "he": "קצב הקריאה שלך ב־{year}",
        "en": "Your reading pace in {year}",
    },
    "stats.pace.total": {"he": "{n} ספרים", "en": "{n} books"},
    "stats.pace.note": {
        "he": "הגרף סופר ספרים לפי תאריך הסיום, ולא את משך הקריאה.",
        "en": "The chart counts books by their finish date, not by reading time.",
    },
    "stats.months": {
        "he": "ינו׳,פבר׳,מרץ,אפר׳,מאי,יוני,יולי,אוג׳,ספט׳,אוק׳,נוב׳,דצמ׳",
        "en": "Jan,Feb,Mar,Apr,May,Jun,Jul,Aug,Sep,Oct,Nov,Dec",
    },
    "stats.rating.eyebrow": {
        "he": "מה נשאר איתך אחרי העמוד האחרון",
        "en": "What stays with you after the last page",
    },
    "stats.rating.title": {"he": "הרגלי הדירוג שלך", "en": "Your rating habits"},
    "stats.rating.note": {
        "he": "{rated} מתוך {total} ספרים דורגו. {waiting} עדיין מחכים לדירוג שלך.",
        "en": "{rated} of {total} books are rated. {waiting} still wait for yours.",
    },
    "stats.five.eyebrow": {
        "he": "יש ספרים שמקבלים מקום מיוחד",
        "en": "Some books get a special place",
    },
    "stats.five.title": {"he": "חמשת הכוכבים שלך", "en": "Your five stars"},
    "stats.five.none": {
        "he": "עוד אין ספר עם חמישה כוכבים בתקופה הזו.",
        "en": "No five-star book in this period yet.",
    },
    "stats.more.eyebrow": {"he": "עוד כמה מבטים", "en": "A few more views"},
    "stats.footnote": {
        "he": "כל התובנות מבוססות על הספרים שסומנו 'נקרא'. אין כאן הערכה של ימי "
        "קריאה בלי תאריכי התחלה וסיום.",
        "en": "Every insight is based on books marked 'Finished'. Reading time is "
        "only counted where start and finish dates exist.",
    },
    "stats.taste.title": {
        "he": "ככה נראה הטעם הספרותי שלך",
        "en": "This is what your taste looks like",
    },
    "stats.taste.body": {
        "he": "בראש רשימת הז'אנרים: {genre} ({genre_n} ספרים). "
        "בראש רשימת הסופרים: {author} ({author_n} ספרים).",
        "en": "Top genre: {genre} ({genre_n} books). "
        "Top author: {author} ({author_n} books).",
    },
    "stats.this_year": {"he": "נקראו השנה", "en": "Read this year"},
    "stats.reading": {"he": "בקריאה עכשיו", "en": "Reading now"},
    "stats.average": {"he": "ממוצע דירוגים", "en": "Average rating"},
    "stats.active_series": {"he": "סדרות פעילות", "en": "Series in progress"},
    "stats.authors": {"he": "הסופרים שלי", "en": "My authors"},
    "stats.top_genre": {"he": "הז'אנר שקראתי הכי הרבה", "en": "Genre I read most"},
    "stats.top_author": {"he": "הסופר שקראתי הכי הרבה", "en": "Author I read most"},
    "stats.avg_days": {"he": "זמן ממוצע לסיים ספר", "en": "Average time to finish"},
    "stats.days": {"he": "{n} ימים", "en": "{n} days"},
    "stats.total": {"he": "סך הכול בספרייה", "en": "Books in the library"},
    "stats.read_n": {"he": "{n} נקראו", "en": "{n} read"},
    "stats.none": {"he": "עוד אין", "en": "None yet"},
    "stats.by_genre": {
        "he": "ספרים שסיימתי לפי ז'אנר",
        "en": "Finished books by genre",
    },
    "stats.by_author": {
        "he": "ספרים שסיימתי לפי סופר",
        "en": "Finished books by author",
    },
    "stats.by_year": {"he": "ספרים שסיימתי בכל שנה", "en": "Books finished per year"},
    "stats.by_rating": {"he": "איך דירגתי", "en": "How I rated"},
    "stats.by_status": {"he": "הספרייה לפי סטטוס", "en": "Library by status"},
    "stats.favorite_rule": {
        "he": "★ סופר אהוב: לפחות 2 ספרים מדורגים, בממוצע 4 ומעלה.",
        "en": "★ Favorite: at least 2 rated books, averaging 4 or more.",
    },
    "column.rank": {"he": "מקום", "en": "Rank"},
    "column.books_read": {"he": "נקראו", "en": "Books read"},
    "column.average": {"he": "ממוצע", "en": "Average"},
    "column.favorite": {"he": "אהוב", "en": "Favorite"},
    "stats.empty.title": {"he": "עוד אין ספרים שנקראו", "en": "No finished books yet"},
    "stats.empty.body": {
        "he": "כשמסמנים ספר כ'נקרא', הוא נספר כאן, והסופר שלו מופיע בטבלה.",
        "en": "Mark a book as finished and it counts here, with its author in "
        "the table.",
    },
    # --- form fields (also the names used in 422 messages) ---
    "field.title": {"he": "שם הספר", "en": "Title"},
    "field.author": {"he": "סופר", "en": "Author"},
    "field.genre": {"he": "ז'אנר", "en": "Genre"},
    "field.status": {"he": "סטטוס", "en": "Status"},
    "field.rating": {"he": "דירוג", "en": "Rating"},
    "field.review": {"he": "ביקורת", "en": "Review"},
    "field.started_at": {"he": "תאריך התחלה", "en": "Started"},
    "field.finished_at": {"he": "תאריך סיום", "en": "Finished"},
    "field.series_name": {"he": "סדרה", "en": "Series"},
    "field.series_position": {"he": "מקום בסדרה", "en": "Number in series"},
    "field.language": {"he": "שפה", "en": "Language"},
    "field.cover_url": {"he": "קישור לכריכה", "en": "Cover link"},
    "form.cover.placeholder": {
        "he": "https://… (ריק: נחפש לבד ב-Google Books וב-Open Library)",
        "en": "https://… (empty: we look in Google Books and Open Library)",
    },
    "form.cover.help": {
        "he": "קישור לתמונת הכריכה. בדרך כלל הכריכה נמצאת לבד ב-Google Books או "
        "ב-Open Library; אם לא, אפשר להעתיק כאן את קישור התמונה מאתר ההוצאה או "
        "מחנות ספרים.",
        "en": "A link to the cover image. Most books get theirs from Google Books "
        "or Open Library by themselves; if not, paste the image link from the "
        "publisher's site or a bookshop.",
    },
    "picker.open": {"he": "בחירת כריכה", "en": "Choose a cover"},
    "picker.title": {"he": "בחירת כריכה", "en": "Choose a cover"},
    "picker.close": {"he": "סגירה", "en": "Close"},
    "picker.current": {"he": "הכריכה הנוכחית", "en": "Current cover"},
    "picker.remove": {
        "he": "הסרת הכריכה (חזרה לכריכה המצוירת)",
        "en": "Remove the cover (back to the drawn one)",
    },
    "picker.search": {"he": "חיפוש כריכה", "en": "Search for a cover"},
    "picker.search.help": {
        "he": "שם הספר והסופר. לא נמצא? נסו את השם המקורי באנגלית, למשל "
        "Heartless Marissa Meyer.",
        "en": "The title and the author. Nothing found? Try the original title, "
        "or another edition's.",
    },
    "picker.go": {"he": "חיפוש", "en": "Search"},
    "picker.searching": {
        "he": "מחפשים ב-Google Books וב-Open Library…",
        "en": "Looking in Google Books and Open Library…",
    },
    "picker.hint": {
        "he": "החיפוש יכול למצוא גם ספרים אחרים: בדקו את השם מתחת לכל כריכה.",
        "en": "A search can find other books too: check the title under each cover.",
    },
    "picker.use": {"he": "בחירה בכריכה הזו", "en": "Use this cover"},
    "picker.none": {
        "he": "לא נמצאו כריכות. נסו את שם הספר המקורי באנגלית, או הדביקו קישור "
        "לתמונה בשדה 'קישור לכריכה'.",
        "en": "No covers found. Try the original title, or paste an image link in "
        "'Cover link'.",
    },
    "picker.english": {"he": "השם באנגלית", "en": "The English title"},
    "picker.english.placeholder": {
        "he": "למשל Heartless Marissa Meyer",
        "en": "e.g. Heartless Marissa Meyer",
    },
    "picker.english.hint": {
        "he": "לספרים רבים בעברית אין כריכה במאגרים. חפשו את הספר בשמו באנגלית: "
        "הכריכה שתבחרו תישמר לספר הזה.",
        "en": "Many Hebrew books have no cover in these sources. Search for the "
        "book by its English title: the cover you choose is saved to this book.",
    },
    "picker.english.go": {"he": "חיפוש באנגלית", "en": "Search in English"},
    "book.cover.change": {"he": "החלפת כריכה", "en": "Change cover"},
    "book.cover.add": {"he": "הוספת כריכה", "en": "Add a cover"},
    "picker.saved": {
        "he": "הכריכה של '{title}' עודכנה",
        "en": "The cover of '{title}' was updated",
    },
    "picker.removed": {
        "he": "הכריכה של '{title}' הוסרה",
        "en": "The cover of '{title}' was removed",
    },
    "covers.find_all": {
        "he": "חיפוש כריכות חסרות",
        "en": "Find missing covers",
    },
    "covers.searching": {
        "he": "מחפשים כריכות לכל הספרים שאין להם… (זה יכול לקחת קצת זמן)",
        "en": "Looking for covers for every book without one… (this can take a while)",
    },
    "covers.found_all": {
        "he": "נמצאו כריכות ל-{found} מתוך {checked} ספרים בלי כריכה",
        "en": "Found covers for {found} of {checked} books without one",
    },
    "covers.none_missing": {
        "he": "לכל הספרים כבר יש כריכה",
        "en": "Every book already has a cover",
    },
    "form.optional": {"he": "לא חובה", "en": "Optional"},
    # --- 422 in words ---
    "error.missing": {"he": "שדה חובה", "en": "is required"},
    "error.empty": {"he": "לא יכול להיות ריק", "en": "can't be empty"},
    "error.too_long": {
        "he": "ארוך מדי (עד {max_length} תווים)",
        "en": "is too long (at most {max_length} characters)",
    },
    "error.at_most": {"he": "חייב להיות לכל היותר {le}", "en": "must be at most {le}"},
    "error.at_least": {
        "he": "חייב להיות לפחות {ge}",
        "en": "must be at least {ge}",
    },
    "error.whole_number": {"he": "חייב להיות מספר שלם", "en": "must be a whole number"},
    "error.unknown_choice": {"he": "ערך לא מוכר", "en": "is not one of the choices"},
    "rule.finished_only": {
        "he": "{field}: אפשר רק לספר שכבר נקרא",
        "en": "{field}: only for a book you have finished",
    },
    "rule.started_only": {
        "he": "תאריך התחלה: אפשר רק לספר בקריאה או שכבר נקרא",
        "en": "Started: only for a book you are reading or have finished",
    },
    "rule.date_order": {
        "he": "תאריך הסיום לא יכול להיות לפני תאריך ההתחלה",
        "en": "The finish date can't be before the start date",
    },
    "rule.position_needs_series": {
        "he": "מקום בסדרה צריך גם שם של סדרה",
        "en": "A number in a series needs the series name too",
    },
    "rule.not_in_future": {"he": "לא יכול להיות בעתיד", "en": "can't be in the future"},
    # --- saving ---
    "save.invalid.title": {
        "he": "צריך לתקן כמה דברים",
        "en": "A few things need fixing",
    },
    "save.conflict.title": {"he": "המקום בסדרה תפוס", "en": "That place is taken"},
    "save.conflict.body": {
        "he": "המקום {position} בסדרה '{series}' כבר תפוס על ידי ספר אחר. בחרו מקום "
        "אחר, או ערכו קודם את הספר השני.",
        "en": "Number {position} in '{series}' already belongs to another book. "
        "Choose another number, or edit the other book first.",
    },
    "save.gone.title": {"he": "הספר כבר לא קיים", "en": "This book is gone"},
    "save.gone.body": {
        "he": "אולי הוא נמחק בחלון אחר. הרשימה רועננה, בחרו ספר אחר.",
        "en": "It may have been deleted in another window. The list is refreshed: "
        "choose another book.",
    },
    "save.unknown.title": {"he": "ייתכן שנשמר", "en": "This may have been saved"},
    "save.unknown.body": {
        "he": "הבקשה נשלחה, אבל התשובה מהשרת אבדה בדרך, אז אי אפשר לדעת אם "
        "השינוי נשמר. לפני שמנסים שוב, פתחו את **הספרייה** ובדקו, כדי לא ליצור "
        "כפילות. מה שהקלדתם נשאר בטופס.",
        "en": "The request was sent, but the server's reply was lost, so we can't "
        "tell whether the change was saved. Before trying again, open the "
        "**Library** and check, so you don't save it twice. What you typed is "
        "still here.",
    },
    "save.unavailable.body": {
        "he": "אין תשובה מ-{url}, אז שום דבר לא נשמר. מה שהקלדתם נשאר בטופס: חכו "
        "רגע (שרת ישן מתעורר תוך דקה) ונסו לשמור שוב.",
        "en": "No reply from {url}, so nothing was saved. What you typed is still "
        "here: wait a moment (a sleeping server needs up to a minute) and save again.",
    },
    # --- add ---
    "add.title": {"he": "הוספת ספר", "en": "Add a book"},
    "add.save": {"he": "הוספה לספרייה", "en": "Add to library"},
    "add.to_library": {"he": "לספרייה", "en": "Go to the library"},
    "add.done": {"he": "'{title}' נוסף לספרייה", "en": "'{title}' was added"},
    # --- edit ---
    "edit.title": {"he": "עריכת ספר", "en": "Edit a book"},
    "edit.choose": {"he": "איזה ספר?", "en": "Which book?"},
    "edit.choose.placeholder": {"he": "בחרו ספר", "en": "Choose a book"},
    "edit.save": {"he": "שמירת השינויים", "en": "Save changes"},
    "edit.nothing": {"he": "אין שינויים לשמירה", "en": "Nothing changed"},
    "edit.done": {"he": "'{title}' נשמר", "en": "'{title}' was saved"},
    "edit.finished": {
        "he": "כל הכבוד! סיימת את '{title}'",
        "en": "Well done! You finished '{title}'",
    },
    "delete.button": {"he": "מחיקה", "en": "Delete"},
    "delete.confirm": {
        "he": "למחוק את '{title}'? אי אפשר לבטל את זה.",
        "en": "Delete '{title}'? This can't be undone.",
    },
    "delete.yes": {"he": "כן, למחוק", "en": "Yes, delete"},
    "delete.cancel": {"he": "ביטול", "en": "Cancel"},
    "delete.done": {"he": "'{title}' נמחק", "en": "'{title}' was deleted"},
}

STATUS_LABELS: dict[Lang, dict[Status, str]] = {
    "he": {
        Status.READING: "בקריאה",
        Status.FINISHED: "נקרא",
        Status.WANT_TO_READ: "רוצה לקרוא",
        Status.UNRELEASED: "טרם יצא",
    },
    "en": {
        Status.READING: "Reading",
        Status.FINISHED: "Finished",
        Status.WANT_TO_READ: "Want to read",
        Status.UNRELEASED: "Unreleased",
    },
}


ISOLATED = frozenset({"title", "author", "series"})  # words the user typed


def t(key: str, lang: Lang, **values: object) -> str:
    """The text for `key` in `lang`, with {placeholders} filled in.

    An unknown key raises KeyError, so a typo fails a test instead of
    showing an empty label."""
    text = TEXTS[key][lang]
    if lang == "he":
        # A book's title, author or series may be in English: isolate it
        # (FSI ... PDI), so the Hebrew sentence around it keeps its order,
        # quote marks and "?"
        values = {
            name: f"\u2068{value}\u2069" if name in ISOLATED else value
            for name, value in values.items()
        }
    return text.format(**values) if values else text
