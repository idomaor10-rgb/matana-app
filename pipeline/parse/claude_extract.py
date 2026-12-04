"""Send one agenda item to Claude and get back validated urban-renewal events.

- Structured outputs: the request carries the JSON schema of ExtractionResponse,
  and the reply is validated again with Pydantic.
- One retry when the reply is not valid (bad JSON, failed validation, or cut off).
- Every call's token usage is added to a UsageTracker, including failed attempts,
  so the cost estimate printed after a run is complete.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

import anthropic
from pydantic import ValidationError

from .schemas import ExtractedEvent, ExtractionResponse

PROMPTS_DIR = Path(__file__).parent / "prompts"
DEFAULT_PROMPT_VERSION = "extract_events_v1"
BULK_MODEL = "claude-haiku-5-5"  # bulk extraction and classification
QUALITY_MODEL = "claude-sonnet-5-5"  # user-facing summaries and hard documents
UNVERIFIED_QUOTE_MAX_CONFIDENCE = 0.5  # quote not found in the source -> send to the review queue

# USD per million tokens: (input, output). Anthropic list prices as of November 2026;
# check https://claude.com/pricing before trusting the estimate.
# Haiku 5.5's price applies to prompts up to 100K tokens; agenda items are far smaller.
PRICES_PER_MTOK = {
    "claude-haiku-5-5": (0.10, 0.50),
    "claude-sonnet-5-5": (2.00, 10.00),
}
CACHE_WRITE_MULTIPLIER = 1.25
CACHE_READ_MULTIPLIER = 0.10


@dataclass
class ModelUsage:
    calls: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    cache_creation_input_tokens: int = 0
    cache_read_input_tokens: int = 0


@dataclass
class UsageTracker:
    by_model: dict[str, ModelUsage] = field(default_factory=dict)

    def add(self, model: str, usage) -> None:
        u = self.by_model.setdefault(model, ModelUsage())
        u.calls += 1
        u.input_tokens += usage.input_tokens or 0
        u.output_tokens += usage.output_tokens or 0
        u.cache_creation_input_tokens += getattr(usage, "cache_creation_input_tokens", 0) or 0
        u.cache_read_input_tokens += getattr(usage, "cache_read_input_tokens", 0) or 0

    def cost_usd(self) -> float:
        total = 0.0
        for model, u in self.by_model.items():
            if model not in PRICES_PER_MTOK:
                continue
            p_in, p_out = PRICES_PER_MTOK[model]
            total += (
                u.input_tokens * p_in
                + u.cache_creation_input_tokens * p_in * CACHE_WRITE_MULTIPLIER
                + u.cache_read_input_tokens * p_in * CACHE_READ_MULTIPLIER
                + u.output_tokens * p_out
            ) / 1_000_000
        return total

    def report(self) -> str:
        lines = ["Token usage:"]
        for model, u in self.by_model.items():
            note = "" if model in PRICES_PER_MTOK else "  (no price on file, not in estimate)"
            lines.append(f"  {model}: {u.calls} calls, {u.input_tokens:,} in / {u.output_tokens:,} out{note}")
        lines.append(f"Estimated cost: ${self.cost_usd():.4f}")
        return "\n".join(lines)


@dataclass
class ItemExtraction:
    status: str  # "ok", "refused", or "failed"
    events: list[dict]  # ExtractedEvent dicts plus quote_found
    model: str
    prompt_version: str
    attempts: int
    error: str | None = None


def load_prompt(version: str = DEFAULT_PROMPT_VERSION) -> str:
    return (PROMPTS_DIR / f"{version}.md").read_text(encoding="utf-8")


def _normalize(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def quote_found(quote: str, source: str) -> bool:
    """True if the quote appears in the source text (ignoring whitespace differences)."""
    q = _normalize(quote)
    return bool(q) and q in _normalize(source)


def _post_check(event: ExtractedEvent, source: str) -> dict:
    d = event.model_dump(mode="json")
    found = quote_found(event.quote_he, source)
    d["quote_found"] = found
    if not found:
        d["confidence"] = min(d["confidence"], UNVERIFIED_QUOTE_MAX_CONFIDENCE)
    return d


def extract_events(
    client: anthropic.Anthropic,
    item_text: str,
    meeting_meta: dict,
    *,
    model: str = BULK_MODEL,
    effort: str = "medium",
    prompt_version: str = DEFAULT_PROMPT_VERSION,
    tracker: UsageTracker | None = None,
) -> ItemExtraction:
    system = load_prompt(prompt_version)
    user = (
        "Meeting metadata:\n"
        f"{json.dumps(meeting_meta, ensure_ascii=False, indent=2)}\n\n"
        f"Agenda item text:\n<item>\n{item_text}\n</item>"
    )
    output_config = {
        "effort": effort,
        "format": {"type": "json_schema", "schema": anthropic.transform_schema(ExtractionResponse)},
    }

    last_error = None
    for attempt in (1, 2):  # first try + one retry
        response = client.messages.create(
            model=model,
            max_tokens=16000,
            system=system,
            messages=[{"role": "user", "content": user}],
            output_config=output_config,
        )
        if tracker is not None:
            tracker.add(model, response.usage)

        if response.stop_reason == "refusal":
            return ItemExtraction("refused", [], model, prompt_version, attempt, error=str(response.stop_details))
        if response.stop_reason == "max_tokens":
            last_error = "response cut off at max_tokens"
            continue

        text = next((b.text for b in response.content if b.type == "text"), "")
        try:
            parsed = ExtractionResponse.model_validate_json(text)
        except ValidationError as e:  # covers invalid JSON too
            last_error = f"invalid output: {e.error_count()} errors, first: {e.errors()[0]['msg']}"
            continue

        events = [_post_check(ev, item_text) for ev in parsed.events]
        return ItemExtraction("ok", events, model, prompt_version, attempt)

    return ItemExtraction("failed", [], model, prompt_version, 2, error=last_error)
