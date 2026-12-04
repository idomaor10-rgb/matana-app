"""Build small Hebrew PDFs that reproduce the extraction problems we expect in real protocols.

- logical PDF: text stored in reading order (the easy case)
- visual PDF: text stored in visual (left-to-right) order, so extraction returns reversed lines
- scanned PDF: the page is only an image, so there is no text layer and OCR is needed

PyMuPDF's insert_text draws characters left to right in the order given and
does no bidi reordering. Drawing the visually reversed string therefore gives
a page that *looks* right but whose text layer is reversed, which is the same
problem many municipal PDFs have.
"""

from __future__ import annotations

from pathlib import Path

from pipeline.extract.hebrew import reverse_line

FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/freefont/FreeSans.ttf",
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "/Library/Fonts/Arial.ttf",
    "C:/Windows/Fonts/arial.ttf",
]

SAMPLE_LINES = [
    "פרוטוקול ישיבת הוועדה המקומית לתכנון ובנייה כפר סבא",
    "ישיבה מס' 2024-15 מיום 12/11/2024",
    "נוכחים: ראש העיר, מהנדסת העיר, חברי הוועדה.",
    "סעיף 4: תכנית התחדשות עירונית מתחם ויצמן.",
    "גוש 6431 חלקות 120, 121. רחוב ויצמן 45-51.",
    "החלטה: הוועדה מחליטה להמליץ לוועדה המחוזית על הפקדת התכנית.",
    "התכנית כוללת 240 יחידות דיור בבניינים של 12 קומות.",
    "ההחלטה התקבלה פה אחד.",
]


def find_hebrew_font() -> str | None:
    for path in FONT_CANDIDATES:
        if Path(path).exists():
            return path
    return None


def _draw(page, lines: list[str], font_path: str) -> None:
    page.insert_font(fontname="heb", fontfile=font_path)
    y = 72
    for line in lines:
        # Right-align roughly: Hebrew pages are right-aligned.
        width = len(line) * 6.2
        page.insert_text((540 - width, y), line, fontname="heb", fontsize=11)
        y += 22


def make_logical_pdf(out: Path, font_path: str, lines: list[str] = SAMPLE_LINES) -> Path:
    import pymupdf

    doc = pymupdf.open()
    _draw(doc.new_page(), lines, font_path)
    doc.save(out)
    return out


def make_visual_pdf(out: Path, font_path: str, lines: list[str] = SAMPLE_LINES) -> Path:
    import pymupdf

    doc = pymupdf.open()
    _draw(doc.new_page(), [reverse_line(line) for line in lines], font_path)
    doc.save(out)
    return out


def make_scanned_pdf(out: Path, font_path: str, lines: list[str] = SAMPLE_LINES) -> Path:
    """Render the (visually correct) page to an image and wrap it in a PDF with no text layer."""
    import pymupdf

    src = pymupdf.open()
    _draw(src.new_page(), [reverse_line(line) for line in lines], font_path)
    pix = src[0].get_pixmap(dpi=200)
    doc = pymupdf.open()
    page = doc.new_page(width=src[0].rect.width, height=src[0].rect.height)
    page.insert_image(page.rect, stream=pix.tobytes("png"))
    doc.save(out)
    return out
