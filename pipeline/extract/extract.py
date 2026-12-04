"""Document -> text, with orientation fixing and an OCR fallback.

Flow for a PDF, page by page:
  1. Extract text with two engines (PyMuPDF and pdfplumber).
  2. For each engine, try the three orientations (as is / reversed words /
     reversed lines) and keep the best-scoring one.
  3. Keep the engine whose best text scores highest.
  4. If the page still looks bad (or has almost no text, e.g. a scan),
     OCR it with Tesseract (Hebrew) and keep the OCR text if it scores better.

Every page records the method that won, e.g. "pymupdf", "pdfplumber+reversed_lines"
or "ocr_tesseract". The document's extraction_method summarizes the pages.
"""

from __future__ import annotations

import hashlib
import shutil
import subprocess
import tempfile
from collections import Counter
from dataclasses import asdict, dataclass, field
from pathlib import Path

from .hebrew import QualityScore, best_orientation, order_score, score_text

OCR_BELOW_SCORE = 0.45  # pages scoring below this get an OCR attempt
MIN_CHARS_FOR_TEXT_PAGE = 40  # fewer extracted characters than this = probably a scanned page
OCR_DPI = 300


@dataclass
class PageResult:
    page_number: int  # 1-based
    method: str
    text: str
    quality: QualityScore
    candidates: dict[str, float] = field(default_factory=dict)  # method -> score, for debugging


@dataclass
class DocumentResult:
    path: str
    content_hash: str
    file_type: str
    extraction_method: str
    quality: QualityScore
    pages: list[PageResult]

    @property
    def text(self) -> str:
        return "\n\f\n".join(p.text for p in self.pages)

    def to_dict(self, include_text: bool = False) -> dict:
        d = {
            "path": self.path,
            "content_hash": self.content_hash,
            "file_type": self.file_type,
            "extraction_method": self.extraction_method,
            "quality": asdict(self.quality) | {"label": self.quality.label},
            "pages": [
                {
                    "page_number": p.page_number,
                    "method": p.method,
                    "quality": asdict(p.quality) | {"label": p.quality.label},
                    "candidates": p.candidates,
                }
                for p in self.pages
            ],
        }
        if include_text:
            d["text"] = self.text
        return d


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def tesseract_available() -> bool:
    if not shutil.which("tesseract"):
        return False
    out = subprocess.run(["tesseract", "--list-langs"], capture_output=True, text=True)
    return "heb" in (out.stdout + out.stderr).split()


def _pymupdf_pages(path: Path) -> list[str]:
    import pymupdf

    with pymupdf.open(path) as doc:
        return [page.get_text("text") for page in doc]


def _pdfplumber_pages(path: Path) -> list[str]:
    import pdfplumber

    with pdfplumber.open(path) as pdf:
        return [(page.extract_text() or "") for page in pdf.pages]


def _ocr_page(path: Path, page_index: int) -> str:
    """Render one PDF page to an image and OCR it with Tesseract (Hebrew + English)."""
    import pymupdf

    with pymupdf.open(path) as doc, tempfile.TemporaryDirectory() as tmp:
        img = Path(tmp) / "page.png"
        doc[page_index].get_pixmap(dpi=OCR_DPI).save(img)
        out = subprocess.run(
            ["tesseract", str(img), "stdout", "-l", "heb+eng", "--psm", "6"],
            capture_output=True,
            text=True,
            check=True,
        )
        return out.stdout


def _best_for_engine(engine: str, raw: str) -> tuple[str, str, QualityScore]:
    orientation, fixed, q = best_orientation(raw)
    method = engine if orientation == "as_is" else f"{engine}+{orientation}"
    return method, fixed, q


def _summarize_method(pages: list[PageResult]) -> str:
    counts = Counter(p.method for p in pages)
    if not counts:
        return "empty"
    if len(counts) == 1:
        return next(iter(counts))
    top, n = counts.most_common(1)[0]
    return f"mixed:{top}({n}/{len(pages)})"


def extract_pdf(path: Path, allow_ocr: bool = True) -> DocumentResult:
    engines = {"pymupdf": _pymupdf_pages(path), "pdfplumber": _pdfplumber_pages(path)}
    n_pages = max(len(p) for p in engines.values())
    ocr_ok = allow_ocr and tesseract_available()

    pages: list[PageResult] = []
    for i in range(n_pages):
        candidates: list[tuple[str, str, QualityScore]] = []
        for engine, page_texts in engines.items():
            raw = page_texts[i] if i < len(page_texts) else ""
            if raw.strip():
                candidates.append(_best_for_engine(engine, raw))
        # Engines often tie on letter quality; word-order evidence (punctuation
        # position, common phrases) then decides which one placed things right.
        candidates.sort(key=lambda c: (round(c[2].score, 2), order_score(c[2])), reverse=True)
        best = candidates[0] if candidates else ("none", "", score_text(""))

        too_short = len(best[1].strip()) < MIN_CHARS_FOR_TEXT_PAGE
        if ocr_ok and (too_short or best[2].score < OCR_BELOW_SCORE):
            ocr_text = _ocr_page(path, i)
            ocr_q = score_text(ocr_text)
            candidates.append(("ocr_tesseract", ocr_text, ocr_q))
            if too_short or ocr_q.score > best[2].score:
                best = ("ocr_tesseract", ocr_text, ocr_q)

        pages.append(
            PageResult(
                page_number=i + 1,
                method=best[0],
                text=best[1],
                quality=best[2],
                candidates={c[0]: c[2].score for c in candidates},
            )
        )

    full_text = "\n".join(p.text for p in pages)
    return DocumentResult(
        path=str(path),
        content_hash=sha256_file(path),
        file_type="pdf",
        extraction_method=_summarize_method(pages),
        quality=score_text(full_text),
        pages=pages,
    )


def extract_docx(path: Path) -> DocumentResult:
    """DOCX stores text in logical order, so no orientation fix is needed. Tables are included."""
    import docx

    d = docx.Document(str(path))
    parts = [p.text for p in d.paragraphs]
    for table in d.tables:
        for row in table.rows:
            cells = []
            for cell in row.cells:
                t = cell.text.strip()
                if t and (not cells or cells[-1] != t):  # merged cells repeat their text
                    cells.append(t)
            parts.append(" | ".join(cells))
    text = "\n".join(parts)
    q = score_text(text)
    # A DOCX has no pages; treat it as one page so events can still cite "page 1".
    page = PageResult(page_number=1, method="docx", text=text, quality=q, candidates={"docx": q.score})
    return DocumentResult(
        path=str(path),
        content_hash=sha256_file(path),
        file_type="docx",
        extraction_method="docx",
        quality=q,
        pages=[page],
    )


def extract_document(path: str | Path, allow_ocr: bool = True) -> DocumentResult:
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        return extract_pdf(path, allow_ocr=allow_ocr)
    if suffix == ".docx":
        return extract_docx(path)
    raise ValueError(f"Unsupported file type: {path.name} (expected .pdf or .docx)")
