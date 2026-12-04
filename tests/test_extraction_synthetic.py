"""End-to-end extraction on generated PDFs that mimic real problems (see synthetic_pdfs.py)."""

import pytest

from pipeline.extract.extract import extract_document, tesseract_available
from tests.synthetic_pdfs import (
    SAMPLE_LINES,
    find_hebrew_font,
    make_logical_pdf,
    make_scanned_pdf,
    make_visual_pdf,
)

FONT = find_hebrew_font()
pytestmark = pytest.mark.skipif(FONT is None, reason="no font with Hebrew glyphs found")


def _lines(result):
    return [line.strip() for line in result.text.strip().splitlines() if line.strip()]


def test_logical_pdf(tmp_path):
    result = extract_document(make_logical_pdf(tmp_path / "logical.pdf", FONT), allow_ocr=False)
    assert _lines(result) == SAMPLE_LINES
    assert result.quality.label == "clean"


def test_visual_order_pdf_is_reversed_back(tmp_path):
    result = extract_document(make_visual_pdf(tmp_path / "visual.pdf", FONT), allow_ocr=False)
    assert _lines(result) == SAMPLE_LINES
    assert result.quality.label == "clean"


@pytest.mark.skipif(not tesseract_available(), reason="tesseract with Hebrew not installed")
def test_scanned_pdf_uses_ocr(tmp_path):
    result = extract_document(make_scanned_pdf(tmp_path / "scanned.pdf", FONT))
    assert result.extraction_method == "ocr_tesseract"
    text = result.text
    for phrase in ["הוועדה המקומית לתכנון ובנייה", "מתחם ויצמן", "פה אחד"]:
        assert phrase in text


def test_scanned_pdf_without_ocr_is_flagged(tmp_path):
    result = extract_document(make_scanned_pdf(tmp_path / "scanned.pdf", FONT), allow_ocr=False)
    assert result.quality.label == "too_little_text"
