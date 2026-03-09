from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import List

from .models import KnowledgeSearchResult, LessonLearned


# ---------------------------------------------------------------------------
# Seed lessons-learned knowledge base
# ---------------------------------------------------------------------------

_SEED_LESSONS: List[LessonLearned] = [
    LessonLearned(
        lesson_id="LL-001",
        title="Early stakeholder alignment prevents late-stage scope changes",
        description="Projects that held structured stakeholder workshops in the first two weeks experienced 60% fewer scope change requests after the planning phase.",
        category="scope",
        outcome="Reduced late scope changes by 60%; improved stakeholder satisfaction scores.",
        tags=["scope", "stakeholder", "workshop", "alignment"],
        project_ref="PROJ-ALPHA",
    ),
    LessonLearned(
        lesson_id="LL-002",
        title="Management reserve protects against budget overruns",
        description="Allocating a 10-15% management reserve at project start provided sufficient buffer to absorb unexpected costs without requiring formal re-baselining in 80% of cases.",
        category="financial",
        outcome="Avoided formal re-baselining in 4 out of 5 projects.",
        tags=["budget", "financial", "reserve", "EVM"],
        project_ref="PROJ-BETA",
    ),
    LessonLearned(
        lesson_id="LL-003",
        title="Technical spikes reduce integration risk significantly",
        description="Running 1-week technical spikes on high-risk integration components before full build reduced critical defects found in UAT by 45%.",
        category="technical",
        outcome="45% fewer critical defects in UAT; faster production deployment.",
        tags=["technical", "spike", "integration", "architecture", "defect"],
        project_ref="PROJ-GAMMA",
    ),
    LessonLearned(
        lesson_id="LL-004",
        title="Weekly SPI tracking gave early schedule warning",
        description="Teams tracking Schedule Performance Index (SPI) weekly caught slippage an average of 3 weeks earlier than teams relying on milestone-only reporting.",
        category="schedule",
        outcome="3-week earlier warning of schedule issues; 70% of delays corrected before critical path impact.",
        tags=["schedule", "SPI", "EVM", "monitoring", "delay"],
        project_ref="PROJ-DELTA",
    ),
    LessonLearned(
        lesson_id="LL-005",
        title="Cross-training eliminates single-point-of-failure resource risk",
        description="Teams where at least two members were trained on each critical skill area had zero unplanned delivery stoppages due to resource absence over a 12-month period.",
        category="resource",
        outcome="Zero unplanned delivery stoppages; improved team morale.",
        tags=["resource", "cross-training", "risk", "capacity", "key person"],
        project_ref="PROJ-EPSILON",
    ),
    LessonLearned(
        lesson_id="LL-006",
        title="Embedding compliance review in sprint gates prevents late penalties",
        description="Projects that included a compliance checklist as part of every sprint review gate avoided all post-delivery compliance rework in a regulated financial services context.",
        category="compliance",
        outcome="Zero compliance rework post-delivery; passed all regulatory audits.",
        tags=["compliance", "audit", "regulatory", "sprint", "gate"],
        project_ref="PROJ-ZETA",
    ),
    LessonLearned(
        lesson_id="LL-007",
        title="Dual-vendor strategy mitigates supply chain risk",
        description="Qualifying two vendors for critical components allowed seamless substitution when the primary vendor experienced a supply disruption, maintaining project schedule.",
        category="external",
        outcome="Zero schedule impact from vendor disruption; resilient supply chain.",
        tags=["vendor", "external", "supply chain", "contingency", "risk"],
        project_ref="PROJ-ETA",
    ),
    LessonLearned(
        lesson_id="LL-008",
        title="Visual risk heat maps accelerate executive decision-making",
        description="Presenting risks as a colour-coded probability/impact matrix reduced executive review meeting time by 40% and increased risk action take-up by sponsors.",
        category="risk",
        outcome="40% faster risk review; higher sponsor engagement with risk management.",
        tags=["risk", "heat map", "dashboard", "executive", "communication"],
        project_ref="PROJ-THETA",
    ),
]


# ---------------------------------------------------------------------------
# TF-IDF-style similarity for semantic search without external libraries
# ---------------------------------------------------------------------------

def _tokenise(text: str) -> List[str]:
    import re
    return re.findall(r"[a-z]{3,}", text.lower())


def _tf(tokens: List[str]) -> dict:
    freq: dict[str, int] = {}
    for t in tokens:
        freq[t] = freq.get(t, 0) + 1
    total = max(1, len(tokens))
    return {t: c / total for t, c in freq.items()}


def _cosine(vec_a: dict, vec_b: dict) -> float:
    keys = set(vec_a) & set(vec_b)
    dot = sum(vec_a[k] * vec_b[k] for k in keys)
    mag_a = math.sqrt(sum(v * v for v in vec_a.values()))
    mag_b = math.sqrt(sum(v * v for v in vec_b.values()))
    if mag_a == 0 or mag_b == 0:
        return 0.0
    return dot / (mag_a * mag_b)


# ---------------------------------------------------------------------------
# Knowledge store
# ---------------------------------------------------------------------------

class KnowledgeStore:
    """In-memory vector-style knowledge repository with TF-similarity search."""

    def __init__(self) -> None:
        self._lessons: List[LessonLearned] = list(_SEED_LESSONS)
        # Pre-compute TF vectors for each lesson
        self._vectors: List[dict] = [
            _tf(_tokenise(f"{ll.title} {ll.description} {' '.join(ll.tags)}"))
            for ll in self._lessons
        ]

    def add_lesson(self, lesson: LessonLearned) -> None:
        self._lessons.append(lesson)
        self._vectors.append(
            _tf(_tokenise(f"{lesson.title} {lesson.description} {' '.join(lesson.tags)}"))
        )

    def search(self, query: str, top_k: int = 5) -> List[KnowledgeSearchResult]:
        q_vec = _tf(_tokenise(query))
        scored = []
        for lesson, vec in zip(self._lessons, self._vectors):
            score = _cosine(q_vec, vec)
            if score > 0:
                scored.append((score, lesson))
        scored.sort(reverse=True, key=lambda x: x[0])
        return [
            KnowledgeSearchResult(
                lesson_id=ll.lesson_id,
                title=ll.title,
                description=ll.description,
                relevance_score=round(score, 4),
                tags=ll.tags,
            )
            for score, ll in scored[:top_k]
        ]

    def all_lessons(self) -> List[LessonLearned]:
        return list(self._lessons)
