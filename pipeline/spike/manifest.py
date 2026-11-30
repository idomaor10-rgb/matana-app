"""The spike's list of protocols: tests/fixtures/protocols/manifest.csv.

One row per document. The source URL and dates travel with the file, so every
extracted fact can link back to the original document.

Columns: file, source_url, doc_type, meeting_date, title
  doc_type: council | planning_committee | subcommittee | mavat | other
  meeting_date: YYYY-MM-DD (leave empty if unknown)
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
PROTOCOLS_DIR = REPO_ROOT / "tests" / "fixtures" / "protocols"
MANIFEST = PROTOCOLS_DIR / "manifest.csv"
FIELDS = ["file", "source_url", "doc_type", "meeting_date", "title"]


@dataclass
class ManifestRow:
    file: str
    source_url: str
    doc_type: str
    meeting_date: str
    title: str

    @property
    def path(self) -> Path:
        return PROTOCOLS_DIR / self.file


def read_manifest(path: Path = MANIFEST) -> list[ManifestRow]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8", newline="") as f:
        return [ManifestRow(**{k: (row.get(k) or "").strip() for k in FIELDS}) for row in csv.DictReader(f)]


def manifest_by_file(path: Path = MANIFEST) -> dict[str, ManifestRow]:
    return {row.file: row for row in read_manifest(path)}
