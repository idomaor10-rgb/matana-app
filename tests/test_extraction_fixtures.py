"""Extraction quality on real protocols (tests/fixtures/protocols + expected_snippets.json).

Each listed document must extract with a usable quality, and every expected
snippet (copied by eye from the PDF) must appear in the text. Skips until
real protocols are added.
"""

import json
import re
from pathlib import Path

import pytest

from pipeline.extract.extract import extract_document

FIXTURES = Path(__file__).parent / "fixtures"
SPEC = json.loads((FIXTURES / "expected_snippets.json").read_text(encoding="utf-8"))
DOCS = SPEC.get("documents", [])


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


@pytest.mark.skipif(not DOCS, reason="no real protocols listed in expected_snippets.json yet")
@pytest.mark.parametrize("doc", DOCS, ids=[d["file"] for d in DOCS] or None)
def test_real_protocol(doc):
    path = FIXTURES / "protocols" / doc["file"]
    if not path.exists():
        pytest.skip(f"{doc['file']} not downloaded")
    result = extract_document(path)
    assert result.quality.score >= doc.get("min_score", 0.6), result.extraction_method
    text = _norm(result.text)
    missing = [s for s in doc["snippets"] if _norm(s) not in text]
    assert not missing, f"snippets not found ({result.extraction_method}): {missing}"
