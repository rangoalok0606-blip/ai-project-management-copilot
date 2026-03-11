from __future__ import annotations

import re
from collections import defaultdict
from typing import List

from .models import ExtractedProjectInfo, IngestedDocument


# Each key maps to list of (pattern, capture_group_index) tuples.
# Patterns use sentence-boundary awareness to avoid over-capture.
KEY_PATTERNS: dict[str, list[str]] = {
    "objectives": [
        r"(?:objective|goal|purpose|aim|vision)[s]?[:\-]\s*([^.\n]{5,120})",
        r"(?:project is|project will|we aim to|we intend to)\s+([^.\n]{5,120})",
    ],
    "deliverables": [
        r"(?:deliverable|output|product|artifact)[s]?[:\-]\s*([^.\n]{3,100})",
        r"(?:will deliver|shall produce|produce|create)\s+([^.\n]{3,100})",
    ],
    "milestones": [
        r"(?:milestone|phase|checkpoint|deadline)[s]?[:\-]\s*([^.\n]{3,100})",
        r"(?:by\s+(?:Q[1-4]|Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[^.\n]{0,80})",
    ],
    "constraints": [
        r"(?:constraint|limitation|restriction|boundary)[s]?[:\-]\s*([^.\n]{3,120})",
        r"(?:must not|cannot|limited to|capped at|no more than)\s+([^.\n]{3,100})",
    ],
    "assumptions": [
        r"(?:assumption|assume|assuming)[s]?[:\-]\s*([^.\n]{3,120})",
        r"(?:it is assumed|we assume|assuming that)\s+([^.\n]{3,100})",
    ],
    "stakeholders": [
        r"(?:stakeholder|sponsor|owner|client|customer|team)[s]?[:\-]\s*([^.\n]{2,100})",
        r"(?:managed by|owned by|led by|sponsored by)\s+([^.\n]{2,80})",
    ],
    "resource_requirements": [
        r"(?:resource|personnel|team member|headcount|staff)[s]?[:\-]\s*([^.\n]{3,100})",
        r"(?:requires?|need[s]?)\s+(?:\d+\s+)?([^.\n]{3,80}(?:developer|engineer|analyst|manager|architect)[^.\n]{0,40})",
    ],
    "dependencies": [
        r"(?:dependenc(?:y|ies)|depend on|requires?)[:\-]\s*([^.\n]{3,100})",
        r"(?:blocked by|waiting on|prerequisite)[s]?[:\-]?\s*([^.\n]{3,100})",
    ],
    "budget_info": [
        r"(?:budget|cost|spend|funding|financial)[:\-]\s*([^.\n]{3,100})",
        r"(?:\$[\d,]+(?:[kKmMbB])?[^.\n]{0,60})",
    ],
    "timeline_info": [
        r"(?:timeline|schedule|duration|timeframe)[:\-]\s*([^.\n]{3,100})",
        r"(?:start(?:ing)?|launch|go.live|release)\s+(?:by\s+)?([^.\n]{3,80}(?:Q[1-4]|\d{4}|month|week)[^.\n]{0,40})",
    ],
}

_JUNK_PATTERN = re.compile(
    r"^(?:the|a|an|and|or|but|for|is|are|was|were|has|have|had|be|been|being|it|this|that|these|those)$",
    re.IGNORECASE,
)


def _clean_item(raw: str) -> str:
    """Strip punctuation tails and normalise whitespace."""
    cleaned = re.sub(r"[.;:,!?]$", "", raw.strip())
    cleaned = re.sub(r"\s{2,}", " ", cleaned)
    return cleaned


def _split_items(raw: str) -> List[str]:
    """Split on commas / semicolons / 'and' only when items look discrete."""
    # Only split on comma/semicolon if total string is not too long (avoids sentence fragmentation)
    if len(raw) < 120:
        parts = re.split(r"[;,]", raw)
    else:
        parts = [raw]
    results = []
    for part in parts:
        item = _clean_item(part)
        tokens = item.split()
        if len(tokens) >= 1 and not _JUNK_PATTERN.match(item) and len(item) >= 3:
            results.append(item)
    return results


def extract_project_info(documents: list[IngestedDocument]) -> ExtractedProjectInfo:
    buckets: dict[str, list[str]] = defaultdict(list)

    for doc in documents:
        lines = doc.text.splitlines() or [doc.text]
        for line in lines:
            line = line.strip()
            if not line or len(line) < 4:
                continue
            for key, patterns in KEY_PATTERNS.items():
                for pattern in patterns:
                    for match in re.finditer(pattern, line, flags=re.IGNORECASE):
                        raw = match.group(1) if match.lastindex else match.group(0)
                        buckets[key].extend(_split_items(raw))

    return ExtractedProjectInfo(**{k: sorted(set(v)) for k, v in buckets.items()})
