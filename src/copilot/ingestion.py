from __future__ import annotations

import re
from collections import defaultdict

from .models import ExtractedProjectInfo, IngestedDocument


KEY_PATTERNS = {
    "objectives": [r"objective[s]?:\s*(.+)", r"goal[s]?:\s*(.+)"],
    "deliverables": [r"deliverable[s]?:\s*(.+)"],
    "milestones": [r"milestone[s]?:\s*(.+)"],
    "constraints": [r"constraint[s]?:\s*(.+)"],
    "assumptions": [r"assumption[s]?:\s*(.+)"],
    "stakeholders": [r"stakeholder[s]?:\s*(.+)"],
    "resource_requirements": [r"resource[s]?:\s*(.+)"],
    "dependencies": [r"dependenc(?:y|ies):\s*(.+)"],
}


def _split_items(raw: str) -> list[str]:
    return [part.strip(" -\t") for part in re.split(r"[,;]|\band\b", raw) if part.strip()]


def extract_project_info(documents: list[IngestedDocument]) -> ExtractedProjectInfo:
    buckets: dict[str, list[str]] = defaultdict(list)

    for doc in documents:
        lines = doc.text.splitlines() or [doc.text]
        for line in lines:
            line = line.strip()
            if not line:
                continue
            for key, patterns in KEY_PATTERNS.items():
                for pattern in patterns:
                    match = re.search(pattern, line, flags=re.IGNORECASE)
                    if match:
                        buckets[key].extend(_split_items(match.group(1)))

    return ExtractedProjectInfo(**{k: sorted(set(v)) for k, v in buckets.items()})
