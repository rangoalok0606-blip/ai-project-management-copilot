from __future__ import annotations

import re
from typing import List, Tuple

from .models import (
    AlertSeverity,
    CommunicationSignal,
    IngestedDocument,
    Sentiment,
    SignalType,
    StakeholderInsight,
)


# (pattern, signal_type, severity, message, action)
_SIGNAL_RULES: List[Tuple[str, SignalType, AlertSeverity, str, str]] = [
    (
        r"change\s+request|add\s+(a\s+)?(?:new\s+)?feature|scope\s+change|modify\s+requirements",
        SignalType.scope_change, AlertSeverity.medium,
        "Potential scope change detected in communication",
        "Initiate formal change request and impact analysis",
    ),
    (
        r"escalat(?:e|ion|ed)|urgent(?:ly)?|critical\s+issue|immediate\s+attention|asap|red\s+flag",
        SignalType.escalation, AlertSeverity.high,
        "Escalation or urgency signal detected",
        "Engage project sponsor and resolve blocker within 24h",
    ),
    (
        r"delay(?:ed|ing)?|behind\s+schedule|slip(?:ped|ping)?|not\s+on\s+track|overdue|late\s+delivery",
        SignalType.delay, AlertSeverity.high,
        "Schedule delay signal detected in communication",
        "Conduct schedule impact analysis and update project plan",
    ),
    (
        r"resource\s+shortage|understaffed|not\s+enough\s+(?:people|time|capacity)|overloaded|overwhelmed",
        SignalType.resource_shortage, AlertSeverity.medium,
        "Resource shortage concern raised in communication",
        "Review resource plan and escalate to resource manager",
    ),
    (
        r"dissatisfied|unhappy|frustrated|disappointed|angry|not\s+happy|not\s+satisfied|concern(?:ed)?",
        SignalType.stakeholder_dissatisfaction, AlertSeverity.medium,
        "Stakeholder dissatisfaction signal detected",
        "Arrange stakeholder meeting to address concerns proactively",
    ),
    (
        r"budget\s+overrun|over\s+budget|cost\s+(?:increase|overrun|blowout)|exceeds?\s+budget",
        SignalType.budget_overrun, AlertSeverity.high,
        "Budget overrun concern detected in communication",
        "Review cost estimates; engage finance and project sponsor",
    ),
    (
        r"conflict|disagreement|dispute|tension|not\s+aligned|misaligned|friction",
        SignalType.conflict, AlertSeverity.medium,
        "Team or stakeholder conflict detected in communication",
        "Facilitate conflict resolution session and clarify roles/decisions",
    ),
]

# Weighted sentiment lexicon: word -> score (-1 to +1)
_SENTIMENT_WORDS = {
    # Strongly positive
    "excellent": 1.0, "outstanding": 1.0, "perfect": 0.9, "great": 0.8,
    "good": 0.6, "approved": 0.7, "aligned": 0.6, "resolved": 0.7,
    "thanks": 0.5, "thank": 0.5, "pleased": 0.7, "happy": 0.7,
    "successful": 0.8, "on track": 0.8, "delivered": 0.7, "completed": 0.6,
    "progress": 0.4, "milestone": 0.3, "agreed": 0.5,
    # Moderately positive
    "ok": 0.2, "fine": 0.2, "acceptable": 0.3, "adequate": 0.3,
    # Negative
    "blocked": -0.8, "issue": -0.5, "complaint": -0.8, "delay": -0.7,
    "escalation": -0.9, "frustrated": -0.8, "concerned": -0.5,
    "problem": -0.6, "risk": -0.4, "missed": -0.7, "failed": -0.9,
    "rejected": -0.8, "unhappy": -0.8, "overrun": -0.7, "conflict": -0.7,
    "urgent": -0.5, "critical": -0.4, "unclear": -0.4, "ambiguous": -0.3,
}

_INFLUENCE_KEYWORDS = {
    "high": ["sponsor", "cto", "ceo", "cfo", "director", "vp", "board", "steering"],
    "medium": ["manager", "lead", "owner", "head", "architect", "analyst"],
    "low": ["developer", "engineer", "tester", "intern", "contractor"],
}


def _compute_sentiment(text: str) -> Tuple[Sentiment, float, List[str]]:
    text_lower = text.lower()
    score = 0.0
    found_words = []
    for word, val in _SENTIMENT_WORDS.items():
        if word in text_lower:
            score += val
            found_words.append(word)
    # Normalise roughly to -1..+1
    clamped = max(-1.0, min(1.0, score / max(1, len(found_words))))
    if clamped > 0.15:
        sentiment = Sentiment.positive
    elif clamped < -0.15:
        sentiment = Sentiment.negative
    else:
        sentiment = Sentiment.neutral
    return sentiment, round(clamped, 3), found_words


def _infer_influence(source: str) -> str:
    src_lower = source.lower()
    for level, keywords in _INFLUENCE_KEYWORDS.items():
        if any(k in src_lower for k in keywords):
            return level
    return "medium"


def analyze_communications(
    documents: list[IngestedDocument],
) -> tuple[list[CommunicationSignal], list[StakeholderInsight]]:
    signals: list[CommunicationSignal] = []
    stakeholder_map: dict[str, list] = {}

    for doc in documents:
        text = doc.text
        text_lower = text.lower()

        # --- Signal detection ---
        for pattern, sig_type, severity, message, action in _SIGNAL_RULES:
            matches = list(re.finditer(pattern, text_lower))
            if matches:
                keywords = list({m.group(0) for m in matches})
                signals.append(CommunicationSignal(
                    signal_type=sig_type,
                    severity=severity,
                    message=message,
                    source_doc_id=doc.doc_id,
                    detected_keywords=keywords[:5],
                    recommended_action=action,
                ))

        # --- Stakeholder sentiment ---
        sentiment, score, keywords = _compute_sentiment(text)
        influence = _infer_influence(doc.source)
        engagement = "disengaged" if "no response" in text_lower else (
            "passive" if len(text.split()) < 30 else "active"
        )
        concerns = [k for k in keywords if _SENTIMENT_WORDS.get(k, 0) < -0.3][:5]
        freq_hint = "high" if len(text.split()) > 200 else ("medium" if len(text.split()) > 60 else "low")

        existing = stakeholder_map.get(doc.source)
        if existing:
            # Merge: average score, union concerns
            prev_score, prev_concerns, prev_freq = existing
            merged_score = round((prev_score + score) / 2, 3)
            merged_concerns = list(set(prev_concerns + concerns))[:8]
            stakeholder_map[doc.source] = [merged_score, merged_concerns, freq_hint]
        else:
            stakeholder_map[doc.source] = [score, concerns, freq_hint]

    insights: list[StakeholderInsight] = []
    for stakeholder, (score, concerns, freq) in stakeholder_map.items():
        if score > 0.15:
            sent = Sentiment.positive
        elif score < -0.15:
            sent = Sentiment.negative
        else:
            sent = Sentiment.neutral
        insights.append(StakeholderInsight(
            stakeholder=stakeholder,
            sentiment=sent,
            sentiment_score=score,
            influence_level=_infer_influence(stakeholder),
            engagement_level="active" if freq == "high" else ("passive" if freq == "medium" else "disengaged"),
            communication_frequency=freq,
            key_concerns=concerns,
            notes=f"Sentiment score {score:+.2f} across analysed communications.",
        ))

    return signals, insights
