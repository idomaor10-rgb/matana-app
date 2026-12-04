"""Pydantic schemas for what Claude extracts from one agenda item."""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field, field_validator

MAX_QUOTE_WORDS = 25


class EventType(str, Enum):
    declaration_approved = "declaration_approved"  # הכרזה על מתחם
    plan_submitted = "plan_submitted"
    discussed_in_committee = "discussed_in_committee"
    approved_for_deposit = "approved_for_deposit"  # הפקדה
    objections_hearing = "objections_hearing"  # דיון בהתנגדויות
    plan_approved = "plan_approved"  # אישור / מתן תוקף
    permit_related = "permit_related"
    developer_selected = "developer_selected"
    other = "other"


class GushHelka(BaseModel):
    gush: int = Field(description="Block number (גוש)")
    helka: list[int] = Field(description="Parcel numbers (חלקות) in this block")


class ExtractedEvent(BaseModel):
    event_type: EventType
    compound_name_he: str | None = Field(
        description="Name of the urban-renewal compound (מתחם) as written in the text, or null if not named"
    )
    streets: list[str] = Field(description="Street names mentioned for this compound, in Hebrew")
    plan_numbers: list[str] = Field(description="Plan numbers exactly as written, e.g. כס/1/1/123 or 416-0123456")
    gush_helka: list[GushHelka]
    decision_he: str = Field(description="One short factual Hebrew sentence: what was decided or discussed")
    quote_he: str = Field(description=f"Exact excerpt copied from the text, at most {MAX_QUOTE_WORDS} words")
    confidence: float = Field(ge=0.0, le=1.0, description="0..1, how sure the text supports this event")

    @field_validator("quote_he")
    @classmethod
    def trim_quote(cls, v: str) -> str:
        # Keep the excerpt exact but short: cut extra words instead of failing the whole item.
        words = v.split()
        return " ".join(words[:MAX_QUOTE_WORDS])


class ExtractionResponse(BaseModel):
    """Top-level object Claude returns. Structured outputs need an object, so the list is wrapped."""

    events: list[ExtractedEvent]
