"""Phase 0: run text extraction on every protocol and report how it went.

Usage (from the repo root):
    python -m pipeline.spike.run_extraction [folder]   # default: tests/fixtures/protocols

Writes, for each document, data/spike/extraction/<name>.txt (the text) and
<name>.json (method and quality per page), plus summary.json, and prints how
many came out clean, needed a reversal fix, needed OCR, or still look bad.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from pipeline.extract.extract import extract_document, tesseract_available
from pipeline.spike.manifest import PROTOCOLS_DIR, REPO_ROOT

OUT_DIR = REPO_ROOT / "data" / "spike" / "extraction"


def category(method: str, label: str) -> str:
    if label in ("garbage", "too_little_text"):
        return "still_bad"
    if "ocr" in method:
        return "needed_ocr"
    if "reversed" in method:
        return "reversed_fixed"
    return "clean"


def main(argv: list[str]) -> int:
    folder = Path(argv[0]) if argv else PROTOCOLS_DIR
    files = sorted(p for p in folder.iterdir() if p.suffix.lower() in (".pdf", ".docx"))
    if not files:
        print(f"No .pdf or .docx files in {folder}")
        return 1
    if not tesseract_available():
        print("Note: Tesseract with Hebrew ('heb') is not installed, so OCR fallback is off.\n")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    rows, counts = [], {"clean": 0, "reversed_fixed": 0, "needed_ocr": 0, "still_bad": 0}
    for path in files:
        try:
            result = extract_document(path)
        except Exception as e:  # keep going: one broken file should not stop the report
            print(f"{path.name}: FAILED ({e})")
            rows.append({"file": path.name, "error": str(e)})
            continue
        cat = category(result.extraction_method, result.quality.label)
        counts[cat] += 1
        (OUT_DIR / f"{path.stem}.txt").write_text(result.text, encoding="utf-8")
        (OUT_DIR / f"{path.stem}.json").write_text(
            json.dumps(result.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8"
        )
        rows.append(
            {
                "file": path.name,
                "pages": len(result.pages),
                "method": result.extraction_method,
                "score": result.quality.score,
                "label": result.quality.label,
                "category": cat,
            }
        )
        print(
            f"{path.name:40} {len(result.pages):>3}p  {result.extraction_method:32} "
            f"score {result.quality.score:.2f}  {result.quality.label:16} -> {cat}"
        )

    summary = {"files": rows, "counts": counts}
    (OUT_DIR / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\nSummary:", ", ".join(f"{k}: {v}" for k, v in counts.items()))
    print(f"Text and details written to {OUT_DIR.relative_to(REPO_ROOT)}/")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
