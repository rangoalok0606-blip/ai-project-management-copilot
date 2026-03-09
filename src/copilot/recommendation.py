from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List

from .models import DecisionRecommendation, RiskCategory, RiskItem


_PLAYBOOKS: Dict[str, Dict] = {
    "schedule": {
        "recommendation": "Reprioritise critical path, add schedule buffers, and adopt weekly progress reviews",
        "rationale": "Schedule delays compound quickly; early intervention with buffer reserves and task reprioritisation has historically reduced slip rates by 30-50%.",
        "expected_impact": "Reduces schedule slippage probability and improves stakeholder confidence in delivery dates.",
        "trade_offs": ["Adding buffer increases cost baseline", "Reprioritisation may affect lower-priority features"],
        "alternatives": ["Fast-track by running activities in parallel", "Crash schedule by adding resources to critical path"],
        "priority": "high",
    },
    "resource": {
        "recommendation": "Cross-train team members, pre-approve a contractor bench, and review utilisation weekly",
        "rationale": "Resource bottlenecks are a leading cause of schedule delay; diversified resourcing de-risks key-person dependency.",
        "expected_impact": "Reduces delivery risk and improves team resilience.",
        "trade_offs": ["Cross-training takes time away from delivery", "Contractors add cost"],
        "alternatives": ["Reduce scope to match available capacity", "Automate repetitive tasks to free up capacity"],
        "priority": "high",
    },
    "technical": {
        "recommendation": "Conduct architectural review, run technical spikes, increase automated test coverage",
        "rationale": "Technical risk discovered late is exponentially more expensive to fix; early validation through spikes and architecture reviews reduces rework.",
        "expected_impact": "Reduces defect leakage, integration failures and late-stage rework costs.",
        "trade_offs": ["Spikes consume sprint capacity", "More tests increase CI pipeline time"],
        "alternatives": ["Adopt proven reference architecture", "Leverage managed services to reduce custom engineering risk"],
        "priority": "high",
    },
    "stakeholder": {
        "recommendation": "Schedule stakeholder alignment workshops, produce clear status dashboards, activate RACI",
        "rationale": "Stakeholder misalignment is a top-5 project failure cause; proactive engagement reduces conflict and late-stage change requests.",
        "expected_impact": "Improves stakeholder buy-in, reduces late scope changes, increases project satisfaction scores.",
        "trade_offs": ["Stakeholder meetings consume PM time", "More visibility may invite more feedback loops"],
        "alternatives": ["Appoint dedicated stakeholder liaison", "Increase reporting frequency during risk period"],
        "priority": "medium",
    },
    "financial": {
        "recommendation": "Implement Earned Value Management, establish management reserve, trigger cost controls",
        "rationale": "EVM provides leading indicators of budget performance; management reserves protect against unforecast spending.",
        "expected_impact": "Early detection of cost overruns allows corrective action before budget breach.",
        "trade_offs": ["EVM implementation requires estimation rigour", "Management reserve reduces available budget visibility"],
        "alternatives": ["Descope lower-value deliverables to protect budget", "Negotiate fixed-price contracts for variable-cost items"],
        "priority": "high",
    },
    "compliance": {
        "recommendation": "Engage compliance team in design phase, integrate compliance gates into governance, run regulatory assessment",
        "rationale": "Compliance issues discovered at delivery can cause project cancellation or significant rework penalty.",
        "expected_impact": "Ensures regulatory compliance is built-in, avoiding late-stage failures and penalties.",
        "trade_offs": ["Compliance reviews slow down delivery pace"],
        "alternatives": ["Hire specialist compliance consultant", "Use certified compliance SaaS solutions"],
        "priority": "high",
    },
    "external_environmental": {
        "recommendation": "Qualify multiple vendors, develop contingency plans, track external dependencies on risk register",
        "rationale": "External factors are uncontrollable but manageable through diversification and contingency planning.",
        "expected_impact": "Reduces exposure to single points of failure from external parties.",
        "trade_offs": ["Multiple vendors increase contract management overhead"],
        "alternatives": ["In-source critical externally-dependent capabilities", "Negotiate SLAs with strong remediation terms"],
        "priority": "medium",
    },
}


@dataclass
class RecommendationMemory:
    """Lightweight RL-inspired memory that adjusts strategy confidence based on feedback."""
    strategy_scores: Dict[str, float] = field(default_factory=dict)

    def update(self, strategy: str, reward: float) -> None:
        """reward: positive for success, negative for failure."""
        current = self.strategy_scores.get(strategy, 0.5)
        updated = max(0.05, min(0.98, current + 0.12 * reward))
        self.strategy_scores[strategy] = round(updated, 3)

    def score(self, strategy: str) -> float:
        return self.strategy_scores.get(strategy, 0.5)


class RecommendationEngine:
    def __init__(self) -> None:
        self.memory = RecommendationMemory()

    def recommend(self, risks: list[RiskItem]) -> list[DecisionRecommendation]:
        recommendations: list[DecisionRecommendation] = []
        seen_categories: set[str] = set()

        for risk in sorted(risks, key=lambda r: r.severity_score, reverse=True):
            cat = risk.category.value
            if cat in seen_categories:
                continue  # one recommendation per category to avoid duplication
            seen_categories.add(cat)

            playbook = _PLAYBOOKS.get(cat, {
                "recommendation": "Assign risk owner and define mitigation plan",
                "rationale": f"Risk of category '{cat}' identified; standard mitigation applies.",
                "expected_impact": "Reduced risk exposure.",
                "trade_offs": [],
                "alternatives": [],
                "priority": "medium",
            })

            memory_boost = self.memory.score(playbook["recommendation"])
            confidence = round(
                0.4 * risk.severity_score + 0.35 * memory_boost + 0.25 * (1 - risk.probability),
                3,
            )

            recommendations.append(DecisionRecommendation(
                recommendation_id=f"REC-{len(recommendations)+1:03}",
                recommendation=playbook["recommendation"],
                rationale=playbook["rationale"],
                expected_impact=playbook["expected_impact"],
                confidence=confidence,
                risk_ids=[risk.risk_id],
                trade_offs=playbook["trade_offs"],
                alternatives=playbook["alternatives"],
                priority=playbook["priority"],
            ))

        return recommendations

    def record_feedback(self, recommendation_id: str, strategy: str, success: bool) -> None:
        """Record outcome feedback to update the RL memory."""
        self.memory.update(strategy, reward=1.0 if success else -1.0)
