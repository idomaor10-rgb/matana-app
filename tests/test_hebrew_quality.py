from pipeline.extract.hebrew import best_orientation, reverse_line, reverse_words, score_text

TEXT = """פרוטוקול ישיבת מועצת העיר כפר סבא מס' 12/24 מיום 04/09/2024
נוכחים: ראש העיר, חברי המועצה.
סעיף 3: הוועדה המקומית לתכנון ובנייה החליטה לאשר את התכנית להפקדה במתחם ויצמן (גוש 6431 חלקה 120).
ההחלטה התקבלה פה אחד. התכנית כוללת 240 יחידות דיור בבניינים של 12 קומות."""


def _apply(fn, text):
    return "\n".join(fn(line) for line in text.splitlines())


def test_reverse_line_round_trip_keeps_numbers():
    line = "ישיבה מס' 2024-15 מיום 12/11/2024 (גוש 6431)"
    assert reverse_line(reverse_line(line)) == line
    assert "2024-15" in reverse_line(line)  # numbers stay readable left-to-right


def test_reverse_words_turns_reversed_word_back():
    assert reverse_words("הדעו תימוקמ") == "ועדה מקומית"


def test_clean_text_scores_high():
    q = score_text(TEXT)
    assert q.label == "clean"
    assert q.final_letter_score > 0.9


def test_reversed_text_scores_low():
    q = score_text(_apply(reverse_words, TEXT))
    assert q.score < 0.3
    assert q.final_letter_score < 0.2


def test_detects_and_fixes_visual_order_lines():
    name, fixed, q = best_orientation(_apply(reverse_line, TEXT))
    assert name == "reversed_lines"
    assert fixed == TEXT


def test_detects_and_fixes_reversed_words():
    name, fixed, _ = best_orientation(_apply(reverse_words, TEXT))
    assert name == "reversed_words"
    assert fixed == TEXT


def test_leaves_good_text_alone():
    name, fixed, _ = best_orientation(TEXT)
    assert name == "as_is"
    assert fixed == TEXT


def test_latin_garbage_is_not_clean():
    # What a PDF with a broken font encoding can look like.
    q = score_text("ÀÉÄ ÏÜÓÅ ×ÒÓ ÕÅÂÔ " * 30)
    assert q.label in ("garbage", "too_little_text")
