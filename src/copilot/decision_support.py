from __future__ import annotations

from typing import List

from .models import (
    Alert,
    AlertSeverity,
    DecisionRecommendation,
    ProjectState,
    RiskItem,
    RiskLevel,
    ScenarioEvaluation,
)


# ---------------------------------------------------------------------------
# Scenario definitions — pre-built common project scenarios
# ---------------------------------------------------------------------------

def evaluate_scenarios(risks: List[RiskItem], alerts: List[Alert]) -> List[ScenarioEvaluation]:
    """Generate scenario evaluations based on detected risk profile."""
    scenarios: List[ScenarioEvaluation] = []
    risk_cats = {r.category.value for r in risks}
    high_risks = [r for r in risks if r.risk_level in (RiskLevel.critical, RiskLevel.high)]
    critical_risks = [r for r in risks if r.risk_level == RiskLevel.critical]

    # Scenario 1 — Schedule risk materialises
    if "schedule" in risk_cats:
        sched_risk = next((r for r in risks if r.category.value == "schedule"), None)
        prob = sched_risk.probability if sched_risk else 0.35
        impact = sched_risk.impact if sched_risk else 0.55
        scenarios.append(ScenarioEvaluation(
            scenario="Schedule Delay Materialises",
            description=(
                "The project misses one or more milestone dates, causing downstream dependency slippage "
                "and potential stakeholder escalation."
            ),
            probability=prob,
            impact_score=impact,
            recommended_response=(
                "Activate schedule recovery plan: fast-track parallel activities, "
                "add buffer to remaining critical path, communicate revised dates to stakeholders early."
            ),
            affected_risks=[r.risk_id for r in risks if r.category.value == "schedule"],
        ))

    # Scenario 2 — Budget overrun
    if "financial" in risk_cats:
        fin_risk = next((r for r in risks if r.category.value == "financial"), None)
        prob = fin_risk.probability if fin_risk else 0.3
        impact = fin_risk.impact if fin_risk else 0.7
        scenarios.append(ScenarioEvaluation(
            scenario="Budget Overrun",
            description=(
                "Project spending exceeds approved baseline, requiring either scope reduction, "
                "additional funding approval, or both."
            ),
            probability=prob,
            impact_score=impact,
            recommended_response=(
                "Trigger management reserve; present re-baseline options to steering committee; "
                "evaluate scope reductions or phased delivery to stay within budget."
            ),
            affected_risks=[r.risk_id for r in risks if r.category.value == "financial"],
        ))

    # Scenario 3 — Key resource departure
    if "resource" in risk_cats:
        res_risk = next((r for r in risks if r.category.value == "resource"), None)
        prob = (res_risk.probability * 0.6) if res_risk else 0.25
        impact = (res_risk.impact * 0.9) if res_risk else 0.65
        scenarios.append(ScenarioEvaluation(
            scenario="Key Resource Departure",
            description=(
                "A critical team member or vendor resource leaves the project unexpectedly, "
                "creating a skills or capacity gap."
            ),
            probability=round(prob, 3),
            impact_score=round(impact, 3),
            recommended_response=(
                "Execute knowledge transfer protocol; activate pre-approved contractor bench; "
                "redistribute workload temporarily while replacement is sourced."
            ),
            affected_risks=[r.risk_id for r in risks if r.category.value == "resource"],
        ))

    # Scenario 4 — Scope creep accumulation
    has_scope_alerts = any(a.category == "scope" for a in alerts)
    if has_scope_alerts or len(high_risks) >= 2:
        scenarios.append(ScenarioEvaluation(
            scenario="Scope Creep Accumulation",
            description=(
                "Multiple small, informal scope changes accumulate without formal approval, "
                "incrementally overloading the team and threatening schedule and budget."
            ),
            probability=0.55,
            impact_score=0.65,
            recommended_response=(
                "Enforce zero-tolerance change control: all scope additions must go through formal change request. "
                "Re-baseline scope statement and communicate boundaries to all stakeholders."
            ),
            affected_risks=[r.risk_id for r in high_risks[:3]],
        ))

    # Scenario 5 — Technical integration failure at UAT
    if "technical" in risk_cats:
        tech_risk = next((r for r in risks if r.category.value == "technical"), None)
        prob = tech_risk.probability if tech_risk else 0.35
        impact = tech_risk.impact if tech_risk else 0.8
        scenarios.append(ScenarioEvaluation(
            scenario="Critical Integration Failure at UAT",
            description=(
                "A major integration defect surfaces during User Acceptance Testing, "
                "blocking sign-off and requiring significant rework."
            ),
            probability=prob,
            impact_score=impact,
            recommended_response=(
                "Implement integration test automation earlier in the pipeline; "
                "run technical spike on highest-risk interfaces; "
                "establish defect severity triage process with clear SLAs."
            ),
            affected_risks=[r.risk_id for r in risks if r.category.value == "technical"],
        ))

    # Scenario 6 — Critical risk compound event
    if len(critical_risks) >= 2:
        scenarios.append(ScenarioEvaluation(
            scenario="Multiple Critical Risks Compound",
            description=(
                "Two or more critical risks materialise simultaneously, creating compounding impact "
                "that exceeds the project's contingency reserves."
            ),
            probability=round(min(0.9, sum(r.probability for r in critical_risks[:3]) * 0.3), 3),
            impact_score=0.95,
            recommended_response=(
                "Convene emergency project steering committee; review project viability; "
                "prepare options paper covering: continue with re-plan, phase delivery, or controlled pause."
            ),
            affected_risks=[r.risk_id for r in critical_risks],
        ))

    scenarios.sort(key=lambda s: s.probability * s.impact_score, reverse=True)
    return scenarios


def perform_tradeoff_analysis(state: ProjectState) -> List[DecisionRecommendation]:
    """
    Generate trade-off recommendations that consider multiple factors simultaneously,
    going beyond single-risk recommendations.
    """
    additional: List[DecisionRecommendation] = []
    risks = state.risks
    alerts = state.alerts

    high_risk_count = sum(1 for r in risks if r.risk_level in (RiskLevel.critical, RiskLevel.high))
    scope_alerts = [a for a in alerts if a.category == "scope"]
    sched_risks = [r for r in risks if r.category.value == "schedule"]
    resource_risks = [r for r in risks if r.category.value == "resource"]
    tech_risks = [r for r in risks if r.category.value == "technical"]

    # Trade-off 1: Schedule vs Scope when both are at risk
    if sched_risks and scope_alerts:
        additional.append(DecisionRecommendation(
            recommendation_id="TO-001",
            recommendation="Freeze scope baseline immediately and focus all capacity on schedule recovery",
            rationale=(
                "Concurrent schedule risk and scope change signals indicate the project is being "
                "over-committed. Freezing scope protects the schedule and prevents compounding risk."
            ),
            expected_impact="Prevents schedule and scope risk from amplifying each other.",
            confidence=0.78,
            risk_ids=[r.risk_id for r in sched_risks],
            trade_offs=[
                "Some requested features will be deferred to a future phase",
                "Short-term stakeholder disappointment over deferred scope",
            ],
            alternatives=[
                "Negotiate phased delivery: core MVP first, enhancements in phase 2",
                "Apply fast-tracking to critical path to recover schedule without scope reduction",
            ],
            priority="high",
        ))

    # Trade-off 2: Resource + Technical risk → automation investment
    if resource_risks and tech_risks:
        additional.append(DecisionRecommendation(
            recommendation_id="TO-002",
            recommendation="Invest in test automation and CI/CD pipelines to multiply limited resource capacity",
            rationale=(
                "When both resource capacity and technical complexity are constrained, "
                "automation returns disproportionate value by reducing manual effort and catching defects earlier."
            ),
            expected_impact=(
                "Reduces manual testing effort by 40-60%; improves defect detection speed; "
                "frees capacity for higher-value delivery activities."
            ),
            confidence=0.72,
            risk_ids=[r.risk_id for r in (resource_risks + tech_risks)[:4]],
            trade_offs=[
                "Upfront effort to build automation pipeline (2-3 sprints)",
                "Team needs time to learn automation tooling",
            ],
            alternatives=[
                "Outsource testing to a specialist QA partner",
                "Use risk-based testing to focus limited QA effort on highest-risk areas",
            ],
            priority="medium",
        ))

    # Trade-off 3: High overall risk → governance escalation
    if high_risk_count >= 3:
        additional.append(DecisionRecommendation(
            recommendation_id="TO-003",
            recommendation=(
                "Escalate project risk status to steering committee and request formal risk review session"
            ),
            rationale=(
                f"{high_risk_count} high/critical risks identified. At this risk density, "
                "project-level decision-making authority needs to be elevated to programme/executive level."
            ),
            expected_impact=(
                "Ensures senior leadership visibility; unlocks resources and decisions that are "
                "beyond project manager authority."
            ),
            confidence=0.85,
            risk_ids=[r.risk_id for r in risks if r.risk_level in (RiskLevel.critical, RiskLevel.high)][:6],
            trade_offs=["Steering committee engagement requires executive preparation time"],
            alternatives=[
                "Create a risk action task force with delegated authority",
                "Commission an independent project health review",
            ],
            priority="critical" if high_risk_count >= 5 else "high",
        ))

    return additional
