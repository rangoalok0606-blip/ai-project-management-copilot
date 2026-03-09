from __future__ import annotations

from collections import defaultdict
from typing import Dict, List, Tuple

from .models import IngestedDocument, RiskCategory, RiskItem, RiskLevel


# keyword -> (weight, display label) — higher weight = stronger signal
_RISK_SIGNALS: Dict[RiskCategory, List[Tuple[str, float]]] = {
    RiskCategory.schedule: [
        ("delay", 1.0), ("slip", 0.9), ("late", 0.8), ("blocked", 0.9),
        ("overdue", 1.0), ("behind schedule", 1.2), ("timeline risk", 1.1),
        ("slow progress", 0.8), ("not on track", 1.0),
    ],
    RiskCategory.resource: [
        ("shortage", 1.0), ("unavailable", 0.9), ("overloaded", 0.9),
        ("capacity", 0.7), ("understaffed", 1.1), ("staffing", 0.7),
        ("turnover", 1.0), ("attrition", 1.0), ("key person", 0.9),
    ],
    RiskCategory.technical: [
        ("defect", 0.9), ("bug", 0.8), ("outage", 1.1), ("integration", 0.7),
        ("architecture", 0.7), ("performance", 0.8), ("scalability", 0.8),
        ("security vulnerability", 1.3), ("technical debt", 0.9), ("regression", 0.9),
    ],
    RiskCategory.stakeholder: [
        ("complaint", 0.9), ("concern", 0.7), ("escalation", 1.1),
        ("misalignment", 1.0), ("dissatisfied", 1.1), ("stakeholder conflict", 1.2),
        ("no response", 0.8), ("disengaged", 0.9), ("opposition", 1.0),
    ],
    RiskCategory.financial: [
        ("overrun", 1.1), ("budget", 0.6), ("cost increase", 1.0),
        ("underfunded", 1.2), ("financial risk", 1.1), ("forecast", 0.6),
        ("variance", 0.8), ("spend", 0.5),
    ],
    RiskCategory.compliance: [
        ("audit", 0.9), ("regulatory", 1.0), ("compliance", 0.8),
        ("gdpr", 1.2), ("legal", 0.9), ("policy", 0.7),
        ("certification", 0.8), ("violation", 1.2),
    ],
    RiskCategory.external: [
        ("vendor", 0.8), ("market", 0.7), ("third.party", 0.9),
        ("supply chain", 1.0), ("force majeure", 1.3), ("pandemic", 1.2),
        ("geopolitical", 1.0), ("dependency", 0.7), ("external factor", 0.8),
    ],
}

_MITIGATION_TEMPLATES: Dict[RiskCategory, Dict[str, List[str]]] = {
    RiskCategory.schedule: {
        "mitigation": [
            "Add schedule buffer (contingency reserve) to critical path activities",
            "Conduct weekly schedule reviews with team leads",
            "Adopt agile/iterative delivery to surface delays early",
        ],
        "avoidance": ["Front-load critical tasks to reduce late-stage pressure"],
        "transfer": ["Include schedule penalty/bonus clauses in vendor contracts"],
        "monitoring": ["Track SPI (Schedule Performance Index) weekly; alert if SPI < 0.9"],
    },
    RiskCategory.resource: {
        "mitigation": [
            "Cross-train team members to reduce key-person dependency",
            "Maintain a pre-approved contractor bench for rapid augmentation",
        ],
        "avoidance": ["Confirm resource commitments before project kick-off"],
        "transfer": ["Outsource non-core activities to specialist vendors"],
        "monitoring": ["Review utilisation monthly; flag >90% allocation as risk"],
    },
    RiskCategory.technical: {
        "mitigation": [
            "Conduct technical spike/proof-of-concept for high-risk components",
            "Increase automated test coverage to catch regressions early",
            "Schedule architectural review before build phase",
        ],
        "avoidance": ["Use proven, well-supported technology stacks"],
        "transfer": ["Engage specialist vendors for high-risk technical domains"],
        "monitoring": ["Track defect density and test pass rate per sprint"],
    },
    RiskCategory.stakeholder: {
        "mitigation": [
            "Schedule bi-weekly alignment sessions with key stakeholders",
            "Produce clear project status reports with visual dashboards",
        ],
        "avoidance": ["Establish RACI and communication plan at project start"],
        "transfer": ["Escalate unresolved conflicts to project steering committee"],
        "monitoring": ["Monitor stakeholder engagement scores and meeting attendance"],
    },
    RiskCategory.financial: {
        "mitigation": [
            "Establish a management reserve (10-15% of budget)",
            "Implement Earned Value Management (EVM) for spend control",
        ],
        "avoidance": ["Validate budget estimates with detailed bottom-up estimating"],
        "transfer": ["Use fixed-price contracts for variable-cost activities"],
        "monitoring": ["Track CPI (Cost Performance Index) monthly; alert if CPI < 0.95"],
    },
    RiskCategory.compliance: {
        "mitigation": [
            "Engage compliance/legal team in design phase — not just at delivery",
            "Build compliance checkpoints into project governance gates",
        ],
        "avoidance": ["Conduct regulatory impact assessment before project start"],
        "transfer": ["Engage specialist compliance consultants for high-risk domains"],
        "monitoring": ["Maintain compliance obligation register and review monthly"],
    },
    RiskCategory.external: {
        "mitigation": [
            "Qualify multiple vendors; avoid single-vendor dependency",
            "Develop business continuity plan for critical external dependencies",
        ],
        "avoidance": ["Reduce external dependencies through in-house capability development"],
        "transfer": ["Require performance bonds and SLAs from critical vendors"],
        "monitoring": ["Track vendor delivery milestones and issue early warning on misses"],
    },
}


def _risk_level_from_severity(score: float) -> RiskLevel:
    if score >= 0.7:
        return RiskLevel.critical
    if score >= 0.45:
        return RiskLevel.high
    if score >= 0.2:
        return RiskLevel.medium
    return RiskLevel.low


class RiskEngine:
    def identify_risks(self, documents: list[IngestedDocument]) -> list[RiskItem]:
        # Maps category -> list of (doc_id, keyword, weight)
        category_hits: Dict[RiskCategory, List[Tuple[str, str, float]]] = defaultdict(list)

        for doc in documents:
            text = doc.text.lower()
            for category, signals in _RISK_SIGNALS.items():
                for keyword, weight in signals:
                    if keyword in text:
                        category_hits[category].append((doc.doc_id, keyword, weight))

        risks: list[RiskItem] = []
        for idx, (category, hits) in enumerate(category_hits.items(), start=1):
            indicators = sorted(set(kw for _, kw, _ in hits))
            doc_ids = sorted(set(did for did, _, _ in hits))
            total_weight = sum(w for _, _, w in hits)
            doc_count = len(doc_ids)

            # Probability: weighted by signal strength and doc spread
            prob = min(0.95, 0.15 + 0.08 * doc_count + 0.04 * total_weight)
            # Impact: driven by number of distinct indicators
            impact = min(0.95, 0.25 + 0.07 * len(indicators))
            severity = round(prob * impact, 3)
            level = _risk_level_from_severity(severity)

            templates = _MITIGATION_TEMPLATES.get(category, {})
            risks.append(RiskItem(
                risk_id=f"R-{idx:03}",
                description=(
                    f"Potential {category.value.replace('_', ' ')} risk identified from "
                    f"{doc_count} document(s) via {len(indicators)} signal(s): {', '.join(indicators[:4])}"
                ),
                category=category,
                trigger_indicators=indicators,
                detection_source=", ".join(doc_ids),
                probability=round(prob, 3),
                impact=round(impact, 3),
                severity_score=severity,
                risk_level=level,
                mitigation_strategies=templates.get("mitigation", []),
                avoidance_actions=templates.get("avoidance", []),
                transfer_options=templates.get("transfer", []),
                monitoring_actions=templates.get("monitoring", []),
            ))

        risks.sort(key=lambda x: x.severity_score, reverse=True)
        for rank, risk in enumerate(risks, start=1):
            risk.priority_rank = rank
        return risks
