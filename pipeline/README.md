# Pipeline (Python)

Phase 0 spike: get text out of Kfar Saba protocols reliably and turn agenda items into
structured events with Claude. Scrapers, matching and alerts come in Phase 1.

```
pipeline/
  common/fetch.py        polite downloader: robots.txt, 2.5 s per host, ETag cache, stops at bot challenges
  extract/hebrew.py      Hebrew quality score + fixes for reversed text
  extract/extract.py     PDF/DOCX -> text: PyMuPDF and pdfplumber, best orientation, Tesseract OCR fallback
  parse/schemas.py       Pydantic models for extracted events
  parse/prompts/         versioned prompts (extract_events_v1.md)
  parse/agenda.py        split a protocol into agenda items (סעיפים)
  parse/claude_extract.py  one Claude call per item, validation, one retry, token + cost tracking
  spike/                 Phase 0 scripts (download, run_extraction, run_parse)
```

## Setup

```bash
python3 -m venv .venv && source .venv/bin/activate     # Python 3.12+
pip install -r pipeline/requirements.txt
# OCR fallback (optional but recommended):
brew install tesseract tesseract-lang                   # macOS
# sudo apt-get install tesseract-ocr tesseract-ocr-heb  # Ubuntu
cp .env.example .env.local                              # then add ANTHROPIC_API_KEY
```

## Run the Phase 0 spike

All commands run from the repo root.

```bash
python -m pytest                                  # unit tests + extraction-quality tests
python -m pipeline.spike.download                 # fetch files in tests/fixtures/protocols/manifest.csv
python -m pipeline.spike.run_extraction           # extract all protocols, print clean/reversed/OCR counts
python -m pipeline.spike.run_parse --dry-run      # show agenda items (no API calls)
python -m pipeline.spike.run_parse --docs 3       # Claude extraction on 3 protocols (costs money)
```

Outputs go to `data/` (git-ignored).

If `download` reports a bot challenge, download the files in your browser instead and save them under
`tests/fixtures/protocols/` with the file names from `manifest.csv`. Then add 3–5 phrases per file,
copied by eye from the PDF, to `tests/fixtures/expected_snippets.json`, for example:

```json
{"documents": [{"file": "council_upl-2024-10-06.pdf", "snippets": ["ישיבת מועצה מן המניין", "מס' 12/24"]}]}
```

`pytest` then checks that the extracted text contains them. That is the extraction-quality test.

## How extraction picks the right text

Each page is extracted by two engines and three orientations: as is, letters reversed inside each word,
and the whole line reversed (with numbers put back). Each candidate gets a Hebrew quality score built from
final letters (ם ן ץ ף ך belong at the end of words), common words, common word pairs, and where
punctuation sits. The best candidate wins. If it still scores low or the page has almost no text, the page
is OCR'd with Tesseract. The method that won is recorded per page and per document (`extraction_method`).

Tested so far only on generated PDFs that reproduce the three problem types (see `tests/synthetic_pdfs.py`).
The score thresholds (`clean` ≥ 0.6, OCR below 0.45) need tuning on real protocols.
