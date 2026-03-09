from __future__ import annotations

from .models import CommunicationSignal, IngestedDocument, StakeholderInsight


NEGATIVE_WORDS = {"blocked", "issue", "complaint", "delay", "escalation", "frustrated"}
POSITIVE_WORDS = {"thanks", "great", "approved", "aligned", "resolved"}


def analyze_communications(documents: list[IngestedDocument]) -> tuple[list[CommunicationSignal], list[StakeholderInsight]]:
    signals: list[CommunicationSignal] = []
    stakeholder_insights: list[StakeholderInsight] = []

    for doc in documents:
        text = doc.text.lower()
        neg_count = sum(w in text for w in NEGATIVE_WORDS)
        pos_count = sum(w in text for w in POSITIVE_WORDS)

        if "change request" in text or "add feature" in text:
            signals.append(
                CommunicationSignal(
                    signal_type="scope_change",
                    severity="medium",
                    message="Potential scope change signal detected in communication",
                    source_doc_id=doc.doc_id,
                )
            )

        if "escalation" in text or "urgent" in text:
            signals.append(
                CommunicationSignal(
                    signal_type="escalation",
                    severity="high",
                    message="Escalation/urgency keywords detected",
                    source_doc_id=doc.doc_id,
                )
            )

        sentiment = "neutral"
        if neg_count > pos_count:
            sentiment = "negative"
        elif pos_count > neg_count:
            sentiment = "positive"

        stakeholder_insights.append(
            StakeholderInsight(
                stakeholder=doc.source,
                sentiment=sentiment,
                influence_level="high" if "sponsor" in doc.source.lower() else "medium",
                engagement_level="low" if "no response" in text else "active",
                notes=f"Signals: +{pos_count}/-{neg_count}",
            )
        )

    return signals, stakeholder_insights
