from __future__ import annotations

from collections import defaultdict

from .models import IngestedDocument, RiskCategory, RiskItem


RISK_RULES = {
    RiskCategory.schedule: ["delay", "slip", "late", "blocked"],
    RiskCategory.resource: ["capacity", "shortage", "unavailable", "overloaded"],
    RiskCategory.technical: ["defect", "integration", "outage", "bug"],
    RiskCategory.stakeholder: ["complaint", "concern", "escalation", "misalignment"],
    RiskCategory.financial: ["overrun", "cost", "budget"],
    RiskCategory.compliance: ["audit", "regulatory", "compliance"],
    RiskCategory.external: ["vendor", "market", "legal", "weather"],
}


class RiskEngine:
    def identify_risks(self, documents: list[IngestedDocument]) -> list[RiskItem]:
        category_hits = defaultdict(list)

        for doc in documents:
            text = doc.text.lower()
            for category, keywords in RISK_RULES.items():
                hits = [k for k in keywords if k in text]
                if hits:
                    category_hits[category].append((doc.doc_id, hits))

        risks: list[RiskItem] = []
        for idx, (category, observations) in enumerate(category_hits.items(), start=1):
            indicators = sorted(set(kw for _, kws in observations for kw in kws))
            prob = min(0.9, 0.2 + 0.1 * len(observations))
            impact = min(0.95, 0.3 + 0.1 * len(indicators))
            severity = round(prob * impact, 2)
            risks.append(
                RiskItem(
                    risk_id=f"R-{idx:03}",
                    description=f"Potential {category.value.replace('_', ' ')} risk detected from project signals",
                    category=category,
                    trigger_indicators=indicators,
                    detection_source=", ".join(sorted(set(doc_id for doc_id, _ in observations))),
                    probability=prob,
                    impact=impact,
                    severity_score=severity,
                    mitigation_strategies=[
                        "Assign risk owner and monitoring cadence",
                        "Define preventive controls and contingency plan",
                    ],
                )
            )

        risks.sort(key=lambda x: x.severity_score, reverse=True)
        for rank, risk in enumerate(risks, start=1):
            risk.priority_rank = rank
        return risks
