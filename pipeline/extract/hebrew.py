"""Hebrew text helpers: tokenizing, orientation fixes, and quality scoring.

Text pulled out of municipal Hebrew PDFs is often in "visual" order: each
line comes out right-to-left reversed, so words read backwards (הדעו instead
of ועדה). This module scores how much a text looks like real Hebrew and
picks the orientation that scores best.

Signals used (none needs a big dictionary):
- Final letters (ך ם ן ף ץ) appear only at the end of a word. In reversed
  text they show up at the start, and their non-final forms show up at the end.
- A short list of very common words (function words + planning vocabulary).
- Common two-word phrases ("כפר סבא", "ראש העיר"), which tell word order.
- Punctuation: in correct text it trails a word ("נוכחים:"), in a reversed
  line it leads (":םיחכונ").
"""

from __future__ import annotations

import re
from dataclasses import dataclass

HEBREW_LETTER = re.compile(r"[א-ת]")
ANY_LETTER = re.compile(r"[^\W\d_]")
# A Hebrew word, allowing geresh/gershayim inside (יח"ד, רח').
HEBREW_TOKEN = re.compile(r"[א-ת]+(?:[\"'׳״][א-ת]+)*")
# Runs that are written left-to-right inside Hebrew lines: numbers, Latin, dates, plan numbers.
LTR_RUN = re.compile(r"[0-9A-Za-z](?:[0-9A-Za-z./:\-,%]*[0-9A-Za-z])?")

FINAL_LETTERS = set("ךםןףץ")
FINAL_TO_REGULAR = {"ך": "כ", "ם": "מ", "ן": "נ", "ף": "פ", "ץ": "צ"}
REGULAR_WITH_FINAL = set(FINAL_TO_REGULAR.values())
MIRROR = str.maketrans("()[]{}<>", ")(][}{><")

# Very common words in council and planning-committee protocols. Kept short on
# purpose: it only needs to separate real Hebrew from reversed or garbled text.
COMMON_WORDS = frozenset(
    """
    של את על עם לא כי או גם זה זו זאת הוא היא הם הן אשר בין לפי כל יש אין אם עד אל אך רק
    כמו לאחר לפני אחרי מול בו בה בהם לו לה להם שלא כך כן מה מי איך היה היתה יהיה יהיו
    ועדה הוועדה הועדה ועדת לוועדה בוועדה מקומית מחוזית משנה תכנון לתכנון ובנייה ובניה בנייה בניה
    תכנית תוכנית התכנית התוכנית תכניות תוכניות לתכנית מועצה המועצה מועצת למועצה במועצה
    העיר עיר ראש סגן עיריית עירייה העירייה כפר סבא ישיבה ישיבת הישיבה פרוטוקול
    החלטה החלטת ההחלטה החלטות הוחלט לאשר מאשרת מאשר אושרה אושר אישור לאישור
    הפקדה להפקדה הפקדת התנגדויות התנגדות דיון לדיון בדיון סעיף נושא מתחם המתחם מתחמי
    פינוי בינוי התחדשות עירונית גוש חלקה חלקות רחוב רח' בקשה היתר יח"ד דירות דיור יחידות
    קומות מגורים שטח מ"ר שטחי חברי חבר נוכחים משתתפים חסרים סדר היום מס' מספר הצעה הצעת
    בעד נגד נמנע נמנעים פה אחד יו"ר מהנדס מהנדסת היועץ המשפטי היועמ"ש מנכ"ל גזבר
    תב"ע תמ"א ציבור ציבורי ציבוריים מבני מבנה בניין בניינים יזם היזם חברת קבלן
    שנת תקציב הצבעה לבקשת בהתאם מתוקף לחוק החוק התכנון
    """.split()
)

COMMON_BIGRAMS = frozenset(
    {
        ("כפר", "סבא"),
        ("ראש", "העיר"),
        ("סדר", "היום"),
        ("מועצת", "העיר"),
        ("פה", "אחד"),
        ("יחידות", "דיור"),
        ("תכנון", "ובנייה"),
        ("תכנון", "ובניה"),
        ("לתכנון", "ובנייה"),
        ("לתכנון", "ובניה"),
        ("ועדה", "מקומית"),
        ("הוועדה", "המקומית"),
        ("הועדה", "המקומית"),
        ("פינוי", "בינוי"),
        ("התחדשות", "עירונית"),
        ("עיריית", "כפר"),
        ("גוש", "חלקה"),
        ("חברי", "מועצה"),
        ("חברי", "המועצה"),
        ("ועדת", "משנה"),
        ("מהנדס", "העיר"),
        ("מהנדסת", "העיר"),
    }
)

TRAILING_PUNCT = ".,:;!?)"
LEADING_PUNCT = ".,:;!?("


def hebrew_tokens(text: str) -> list[str]:
    return HEBREW_TOKEN.findall(text)


def reverse_words(line: str) -> str:
    """Reverse the letters inside each Hebrew word, keep word order."""
    return HEBREW_TOKEN.sub(lambda m: m.group(0)[::-1], line)


def reverse_line(line: str) -> str:
    """Turn a visual-order line into logical order.

    Reverse the whole line, then flip back the left-to-right runs (numbers,
    Latin, dates) that the full reversal broke, and mirror brackets.
    """
    flipped = line[::-1].translate(MIRROR)
    return LTR_RUN.sub(lambda m: m.group(0)[::-1], flipped)


ORIENTATIONS = {
    "as_is": lambda line: line,
    "reversed_words": reverse_words,
    "reversed_lines": reverse_line,
}


@dataclass(frozen=True)
class QualityScore:
    """How much a text looks like readable Hebrew. All ratios are 0..1."""

    hebrew_letter_ratio: float  # Hebrew letters / all letters
    token_count: int  # Hebrew words with 2+ letters
    common_word_ratio: float  # share of words found in COMMON_WORDS
    final_letter_score: float  # share of final-letter evidence that fits correct order
    bigram_hits: int  # common two-word phrases found
    punctuation_score: float  # share of attached punctuation that trails (correct) vs leads
    score: float  # combined 0..1, used to compare candidates and set thresholds

    @property
    def label(self) -> str:
        if self.token_count < 20:
            return "too_little_text"
        if self.score >= 0.6:
            return "clean"
        if self.score >= 0.3:
            return "suspect"
        return "garbage"


def score_text(text: str) -> QualityScore:
    letters = ANY_LETTER.findall(text)
    heb_letters = HEBREW_LETTER.findall(text)
    heb_ratio = len(heb_letters) / len(letters) if letters else 0.0

    tokens = [t for t in hebrew_tokens(text) if len(t) >= 2]
    n = len(tokens)
    common = sum(1 for t in tokens if t in COMMON_WORDS)
    common_ratio = common / n if n else 0.0

    good = bad = 0
    for t in tokens:
        bare = t.replace('"', "").replace("'", "").replace("׳", "").replace("״", "")
        if not bare:
            continue
        for i, ch in enumerate(bare):
            if ch in FINAL_LETTERS:
                if i == len(bare) - 1:
                    good += 1
                else:
                    bad += 1
        # A regular form of a final-capable letter at the very end is wrong
        # (except in abbreviations, which carry a geresh/gershayim).
        if len(bare) > 1 and bare[-1] in REGULAR_WITH_FINAL and bare == t:
            bad += 1
    final_score = good / (good + bad) if (good + bad) else 0.5

    bigrams = 0
    for line in text.splitlines():
        words = hebrew_tokens(line)
        bigrams += sum(1 for a, b in zip(words, words[1:]) if (a, b) in COMMON_BIGRAMS)

    trailing = leading = 0
    for raw in text.split():
        if not HEBREW_LETTER.search(raw):
            continue
        if raw[-1] in TRAILING_PUNCT and HEBREW_LETTER.match(raw[0]):
            trailing += 1
        if raw[0] in LEADING_PUNCT and HEBREW_LETTER.match(raw[-1]):
            leading += 1
    punct_score = trailing / (trailing + leading) if (trailing + leading) else 0.5

    # Combined score. Common words: real protocol text has roughly 15-35% of
    # its words in the list; 12%+ counts as full marks.
    common_part = min(1.0, common_ratio / 0.12)
    score = heb_ratio * (0.5 * final_score + 0.5 * common_part) if n else 0.0

    return QualityScore(
        hebrew_letter_ratio=round(heb_ratio, 3),
        token_count=n,
        common_word_ratio=round(common_ratio, 3),
        final_letter_score=round(final_score, 3),
        bigram_hits=bigrams,
        punctuation_score=round(punct_score, 3),
        score=round(score, 3),
    )


def order_score(q: QualityScore) -> float:
    """Word-order evidence. Only matters to choose between per-word and per-line reversal."""
    return q.bigram_hits * 2 + (q.punctuation_score - 0.5) * 4


def best_orientation(text: str) -> tuple[str, str, QualityScore]:
    """Try every orientation and return (name, fixed_text, score) for the best one."""
    results = []
    for name, fn in ORIENTATIONS.items():
        fixed = "\n".join(fn(line) for line in text.splitlines())
        results.append((name, fixed, score_text(fixed)))
    # Letter-level quality first; word-order evidence breaks the tie between
    # "reversed_words" and "reversed_lines", whose words are identical.
    results.sort(key=lambda r: (round(r[2].score, 2), order_score(r[2])), reverse=True)
    best = results[0]
    # Prefer leaving text untouched unless a fix is clearly better.
    as_is = next(r for r in results if r[0] == "as_is")
    if best[0] != "as_is" and best[2].score - as_is[2].score < 0.05 and order_score(best[2]) <= order_score(as_is[2]):
        return as_is
    return best
