"""Phase 0: run the Claude extraction prompt on a few protocols and show the JSON.

Usage (from the repo root; needs ANTHROPIC_API_KEY in .env or the environment):
    python -m pipeline.spike.run_parse --docs 3
    python -m pipeline.spike.run_parse --dry-run          # show agenda items, call nothing
    python -m pipeline.spike.run_parse --file council_2026-01-14.pdf --max-items 5

This spends API credits. --max-items caps the number of Claude calls per document.
Output: data/spike/parse/<name>.json, plus a token and cost summary at the end.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from pipeline.extract.extract import extract_document
from pipeline.parse.agenda import split_agenda_items
from pipeline.spike.manifest import PROTOCOLS_DIR, REPO_ROOT, manifest_by_file

OUT_DIR = REPO_ROOT / "data" / "spike" / "parse"


def load_env() -> None:
    try:
        from dotenv import load_dotenv
    except ImportError:
        return
    for name in (".env.local", ".env"):
        load_dotenv(REPO_ROOT / name, override=False)


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--docs", type=int, default=3, help="how many documents to parse (default 3)")
    ap.add_argument("--file", action="append", help="parse this file from tests/fixtures/protocols (repeatable)")
    ap.add_argument("--max-items", type=int, default=40, help="max agenda items per document (default 40)")
    ap.add_argument("--model", default=None, help="default: claude-haiku-5-5")
    ap.add_argument("--effort", default="medium", choices=["low", "medium", "high"])
    ap.add_argument("--dry-run", action="store_true", help="split into agenda items and stop (no API calls)")
    args = ap.parse_args(argv)

    meta_rows = manifest_by_file()
    if args.file:
        files = [PROTOCOLS_DIR / f for f in args.file]
    else:
        files = sorted(p for p in PROTOCOLS_DIR.iterdir() if p.suffix.lower() in (".pdf", ".docx"))[: args.docs]
    if not files:
        print(f"No protocols in {PROTOCOLS_DIR}")
        return 1

    client = tracker = None
    if not args.dry_run:
        load_env()
        import anthropic

        from pipeline.parse.claude_extract import UsageTracker

        client = anthropic.Anthropic()
        tracker = UsageTracker()

    from pipeline.parse.claude_extract import BULK_MODEL, DEFAULT_PROMPT_VERSION, extract_events

    model = args.model or BULK_MODEL
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for path in files:
        doc = extract_document(path)
        items = split_agenda_items([p.text for p in doc.pages])[: args.max_items]
        row = meta_rows.get(path.name)
        meeting_meta = {
            "city": "כפר סבא",
            "doc_type": row.doc_type if row else "unknown",
            "meeting_date": row.meeting_date if row else None,
            "title": row.title if row else path.stem,
        }
        print(f"\n=== {path.name}: {len(items)} agenda items ({doc.extraction_method}, quality {doc.quality.score:.2f})")
        if args.dry_run:
            for it in items:
                first = it.text.splitlines()[0][:80] if it.text else ""
                print(f"  [{it.label:>10}] p{it.page_number:<3} {len(it.text):>6} chars  {first}")
            continue

        results = []
        for it in items:
            r = extract_events(client, it.text, meeting_meta, model=model, effort=args.effort, tracker=tracker)
            for ev in r.events:
                ev["page_number"] = it.page_number
            results.append({"item": it.label, "page_number": it.page_number, **r.__dict__})
            if r.events or r.status != "ok":
                print(f"  [{it.label}] p{it.page_number} {r.status}: {len(r.events)} event(s)" + (f" ({r.error})" if r.error else ""))
                for ev in r.events:
                    print("    " + json.dumps(ev, ensure_ascii=False))

        out = {
            "file": path.name,
            "source_url": row.source_url if row else None,
            "content_hash": doc.content_hash,
            "extraction_method": doc.extraction_method,
            "model": model,
            "prompt_version": DEFAULT_PROMPT_VERSION,
            "items": results,
        }
        (OUT_DIR / f"{path.stem}.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")

    if tracker is not None:
        print("\n" + tracker.report())
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
