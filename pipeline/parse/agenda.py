"""Split a protocol's text into agenda items (סעיפים) so each Claude call sees one item.

Version 0: header patterns are guesses based on common protocol layouts and
must be checked against real Kfar Saba protocols. When no header is found,
the text is cut into size-limited chunks on line boundaries instead.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

# "סעיף 3", "סעיף מס' 3:", "נושא מס' 3", "סעיף 3." at the start of a line.
ITEM_HEADER = re.compile(
    r"^[ \t]*(?:סעיף|נושא)[ \t]*(?:מס['׳.]?|מספר)?[ \t]*[:.\-]?[ \t]*(\d{1,3})\b",
    re.MULTILINE,
)
MAX_CHUNK_CHARS = 12_000


@dataclass
class AgendaItem:
    index: int  # 0-based position in the document
    label: str  # item number as written ("3"), or "chunk-2" for size-based chunks
    page_number: int  # page where the item starts (1-based)
    text: str


def _page_at(offset: int, page_starts: list[int]) -> int:
    page = 1
    for i, start in enumerate(page_starts):
        if offset >= start:
            page = i + 1
    return page


def split_agenda_items(pages: list[str]) -> list[AgendaItem]:
    """Split page texts into agenda items. `pages` is the text of each page in order."""
    page_starts, parts, pos = [], [], 0
    for text in pages:
        page_starts.append(pos)
        parts.append(text)
        pos += len(text) + 1
    full = "\n".join(parts)

    headers = list(ITEM_HEADER.finditer(full))
    if len(headers) >= 2:
        items = []
        # Text before the first item (attendees, agenda list) is kept as item "preamble".
        bounds = [(m.start(), m.group(1)) for m in headers]
        if bounds[0][0] > 0 and full[: bounds[0][0]].strip():
            items.append(("preamble", 0, bounds[0][0]))
        for i, (start, label) in enumerate(bounds):
            end = bounds[i + 1][0] if i + 1 < len(bounds) else len(full)
            items.append((label, start, end))
        result = []
        for label, start, end in items:
            for j, (chunk_start, chunk) in enumerate(_cap_size(full[start:end], start)):
                result.append(
                    AgendaItem(
                        index=len(result),
                        label=label if j == 0 else f"{label}-part{j + 1}",
                        page_number=_page_at(chunk_start, page_starts),
                        text=chunk.strip(),
                    )
                )
        return [r for r in result if r.text]

    return [
        AgendaItem(index=i, label=f"chunk-{i + 1}", page_number=_page_at(start, page_starts), text=chunk.strip())
        for i, (start, chunk) in enumerate(_cap_size(full, 0))
        if chunk.strip()
    ]


def _cap_size(text: str, base_offset: int) -> list[tuple[int, str]]:
    """Cut text into pieces of at most MAX_CHUNK_CHARS on line boundaries."""
    if len(text) <= MAX_CHUNK_CHARS:
        return [(base_offset, text)]
    pieces, start = [], 0
    while start < len(text):
        end = min(start + MAX_CHUNK_CHARS, len(text))
        if end < len(text):
            newline = text.rfind("\n", start, end)
            if newline > start:
                end = newline
        pieces.append((base_offset + start, text[start:end]))
        start = end
    return pieces
