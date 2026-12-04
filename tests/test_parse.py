"""Schema validation, agenda splitting and the Claude call's retry logic (with a fake client: no API calls)."""

import json
from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from pipeline.parse.agenda import split_agenda_items
from pipeline.parse.claude_extract import UsageTracker, extract_events, quote_found
from pipeline.parse.schemas import ExtractionResponse

ITEM = "סעיף 4: תכנית התחדשות עירונית מתחם ויצמן. החלטה: הוועדה מחליטה להמליץ לוועדה המחוזית על הפקדת התכנית."

GOOD_EVENT = {
    "event_type": "approved_for_deposit",
    "compound_name_he": "מתחם ויצמן",
    "streets": ["ויצמן"],
    "plan_numbers": [],
    "gush_helka": [{"gush": 6431, "helka": [120, 121]}],
    "decision_he": "הוועדה המליצה להפקיד את תכנית מתחם ויצמן.",
    "quote_he": "הוועדה מחליטה להמליץ לוועדה המחוזית על הפקדת התכנית",
    "confidence": 0.95,
}


# --- schemas ---------------------------------------------------------------
def test_valid_response_parses():
    r = ExtractionResponse.model_validate({"events": [GOOD_EVENT]})
    assert r.events[0].gush_helka[0].helka == [120, 121]


def test_empty_list_is_valid():
    assert ExtractionResponse.model_validate({"events": []}).events == []


def test_unknown_event_type_rejected():
    with pytest.raises(ValidationError):
        ExtractionResponse.model_validate({"events": [GOOD_EVENT | {"event_type": "rumor"}]})


def test_confidence_out_of_range_rejected():
    with pytest.raises(ValidationError):
        ExtractionResponse.model_validate({"events": [GOOD_EVENT | {"confidence": 1.5}]})


def test_long_quote_is_trimmed_to_25_words():
    long_quote = " ".join(["מילה"] * 40)
    r = ExtractionResponse.model_validate({"events": [GOOD_EVENT | {"quote_he": long_quote}]})
    assert len(r.events[0].quote_he.split()) == 25


def test_quote_found_ignores_whitespace():
    assert quote_found("להמליץ   לוועדה\nהמחוזית", ITEM)
    assert not quote_found("הוועדה אישרה את התכנית", ITEM)


# --- agenda splitting -----------------------------------------------------
def test_split_on_item_headers_with_pages():
    pages = [
        "פרוטוקול ישיבה\nנוכחים: חברי הוועדה\nסעיף 1: אישור פרוטוקול\nאושר.",
        "סעיף מס' 2: מתחם ויצמן\nהוחלט להמליץ על הפקדה.\nסעיף 3. שונות",
    ]
    items = split_agenda_items(pages)
    assert [i.label for i in items] == ["preamble", "1", "2", "3"]
    assert [i.page_number for i in items] == [1, 1, 2, 2]


def test_split_falls_back_to_chunks():
    items = split_agenda_items(["טקסט בלי כותרות סעיפים " * 10])
    assert len(items) == 1 and items[0].label == "chunk-1"


# --- Claude call (fake client) ------------------------------------------------
class FakeMessages:
    def __init__(self, replies):
        self.replies = list(replies)
        self.calls = 0

    def create(self, **kwargs):
        self.calls += 1
        text, stop = self.replies.pop(0)
        return SimpleNamespace(
            stop_reason=stop,
            stop_details=None,
            content=[SimpleNamespace(type="text", text=text)],
            usage=SimpleNamespace(input_tokens=1000, output_tokens=200),
        )


def _client(*replies):
    return SimpleNamespace(messages=FakeMessages(replies))


def test_ok_on_first_try_and_cost_tracked():
    client = _client((json.dumps({"events": [GOOD_EVENT]}, ensure_ascii=False), "end_turn"))
    tracker = UsageTracker()
    r = extract_events(client, ITEM, {}, tracker=tracker)
    assert r.status == "ok" and r.attempts == 1
    assert r.events[0]["quote_found"] is True
    assert tracker.by_model["claude-haiku-5-5"].calls == 1
    assert tracker.cost_usd() == pytest.approx((1000 * 0.10 + 200 * 0.50) / 1e6)


def test_retries_once_on_invalid_json():
    client = _client(("{not json", "end_turn"), (json.dumps({"events": []}), "end_turn"))
    tracker = UsageTracker()
    r = extract_events(client, ITEM, {}, tracker=tracker)
    assert r.status == "ok" and r.attempts == 2
    assert tracker.by_model["claude-haiku-5-5"].calls == 2  # the failed attempt is billed too


def test_gives_up_after_second_failure():
    client = _client(("{bad", "end_turn"), ('{"events": [{"x": 1}]}', "end_turn"))
    r = extract_events(client, ITEM, {})
    assert r.status == "failed" and client.messages.calls == 2


def test_unfound_quote_lowers_confidence():
    event = GOOD_EVENT | {"quote_he": "הוועדה אישרה סופית את התכנית"}
    client = _client((json.dumps({"events": [event]}, ensure_ascii=False), "end_turn"))
    r = extract_events(client, ITEM, {})
    assert r.events[0]["quote_found"] is False
    assert r.events[0]["confidence"] <= 0.5
