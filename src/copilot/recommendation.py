from __future__ import annotations

from dataclasses import dataclass, field

from .models import DecisionRecommendation, RiskItem


@dataclass
class RecommendationMemory:
    strategy_scores: dict[str, float] = field(default_factory=dict)

    def update(self, strategy: str, reward: float) -> None:
        current = self.strategy_scores.get(strategy, 0.5)
        self.strategy_scores[strategy] = max(0.0, min(1.0, current + 0.1 * reward))

    def score(self, strategy: str) -> float:
        return self.strategy_scores.get(strategy, 0.5)


class RecommendationEngine:
    def __init__(self) -> None:
        self.memory = RecommendationMemory()

    def recommend(self, risks: list[RiskItem]) -> list[DecisionRecommendation]:
        recommendations: list[DecisionRecommendation] = []

        for risk in risks[:5]:
            base_strategy = {
                "schedule": "Reprioritize tasks and add schedule buffers",
                "resource": "Reallocate or augment critical resources",
                "technical": "Run technical spike and early integration testing",
                "stakeholder": "Conduct alignment workshop with key stakeholders",
                "financial": "Review cost baseline and trigger cost controls",
                "compliance": "Engage compliance review early in execution",
                "external_environmental": "Develop vendor/contingency fallback plans",
            }.get(risk.category.value, "Assign owner and mitigation plan")

            confidence = round((risk.severity_score + self.memory.score(base_strategy)) / 2, 2)
            recommendations.append(
                DecisionRecommendation(
                    recommendation=base_strategy,
                    rationale=f"Derived from {risk.category.value} signals and historical outcomes",
                    expected_impact="Reduced risk exposure and improved delivery confidence",
                    confidence=confidence,
                )
            )

        return recommendations
