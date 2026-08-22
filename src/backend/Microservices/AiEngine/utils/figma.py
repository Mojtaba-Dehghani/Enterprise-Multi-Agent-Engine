"""Helpers for Figma URLs embedded in user prompts."""
from __future__ import annotations

import re

# Match a Figma file/design/proto link in free text (stops at whitespace or common delimiters).
_FIGMA_URL_RE = re.compile(
    r"https?://(?:www\.)?figma\.com/(?:file|design|proto)/[^\s)\]\"'<>]+",
    re.IGNORECASE,
)


def extract_figma_url(text: str | None) -> str | None:
    """Return the first Figma URL found in *text*, or None."""
    if not text:
        return None
    match = _FIGMA_URL_RE.search(text)
    return match.group(0) if match else None
