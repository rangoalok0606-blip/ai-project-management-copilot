from copilot.communication import analyze_communications
from copilot.decision_support import evaluate_scenarios, perform_tradeoff_analysis
from copilot.ingestion import extract_project_info
from copilot.knowledge import KnowledgeStore
from copilot.main import run_pipeline
from copilot.models import (
    AlertSeverity,
    DocumentType,
    IngestedDocument,
    RiskLevel,
)
from copilot.monitoring import generate_alerts
from copilot.recommendation import RecommendationEngine
from copilot.risk_engine import RiskEngine
from copilot.scope_engine import ScopePlanningEngine


def sample_docs():
    return [
        IngestedDocument(
            doc_id="d1",
            doc_type=DocumentType.charter,
            source="Project Sponsor",
            text=(
                "Objectives: Launch MVP payment platform. "
                "Deliverables: Mobile app, Payment API, Reporting Dashboard. "
                "Milestones: Phase 1 by Q2 2026. "
                "Constraints: Budget capped at $500k. Must pass PCI-DSS compliance audit. "
                "Stakeholders: CTO, Finance Director. "
                "Assumptions: Cloud infrastructure will be available. "
                "Dependencies: Third-party payment gateway integration."
            ),
        ),
        IngestedDocument(
            doc_id="d2",
            doc_type=DocumentType.email,
            source="Stakeholder A",
            text=(
                "Urgent escalation: we are behind schedule and the team is overloaded. "
                "There is a resource shortage and the integration is blocked. "
                "Budget overrun is likely. Change request received to add a new FX feature. "
                "The compliance officer is frustrated and has raised a regulatory concern."
            ),
        ),
    ]


def test_ingestion():
    docs = sample_docs()
    info = extract_project_info(docs)
    assert info.objectives, "Should extract objectives"
    assert info.deliverables, "Should extract deliverables"
    assert info.constraints, "Should extract constraints"


def test_scope_engine():
    docs = sample_docs()
    info = extract_project_info(docs)
    scope = ScopePlanningEngine.generate_scope_statement(info)
    wbs = ScopePlanningEngine.generate_wbs(info)
    scope_changes = ScopePlanningEngine.detect_scope_changes(docs)

    assert scope.project_deliverables, "Scope should have deliverables"
    assert scope.out_of_scope, "Scope should have out-of-scope items"
    assert scope.acceptance_criteria, "Scope should have acceptance criteria"
    assert len(wbs) >= 6, "WBS should have at least 6 nodes"
    assert scope_changes, "Should detect scope change signals from 'change request' in doc"


def test_risk_engine():
    docs = sample_docs()
    risks = RiskEngine().identify_risks(docs)
    assert risks, "Should identify at least one risk"
    categories = {r.category.value for r in risks}
    assert "schedule" in categories or "resource" in categories, "Should identify schedule or resource risk"
    for r in risks:
        assert 0 <= r.probability <= 1
        assert 0 <= r.impact <= 1
        assert r.severity_score == round(r.probability * r.impact, 3)
        assert r.risk_level in list(RiskLevel)
        assert r.mitigation_strategies, "Every risk should have mitigation strategies"


def test_risk_priority_ranking():
    docs = sample_docs()
    risks = RiskEngine().identify_risks(docs)
    scores = [r.severity_score for r in risks]
    assert scores == sorted(scores, reverse=True), "Risks should be sorted by severity descending"
    for i, r in enumerate(risks, start=1):
        assert r.priority_rank == i


def test_communication_analysis():
    docs = sample_docs()
    signals, insights = analyze_communications(docs)
    assert signals, "Should detect communication signals"
    sig_types = {s.signal_type.value for s in signals}
    assert "escalation" in sig_types or "delay" in sig_types, "Should detect escalation or delay"
    assert insights, "Should produce stakeholder insights"
    for si in insights:
        assert -1.0 <= si.sentiment_score <= 1.0
        assert si.influence_level in ("high", "medium", "low")


def test_recommendation_engine():
    docs = sample_docs()
    risks = RiskEngine().identify_risks(docs)
    recs = RecommendationEngine().recommend(risks)
    assert recs, "Should produce recommendations"
    for r in recs:
        assert r.recommendation_id.startswith("REC-")
        assert 0 <= r.confidence <= 1
        assert r.trade_offs is not None
        assert r.alternatives is not None


def test_monitoring_alerts():
    docs = sample_docs()
    risks = RiskEngine().identify_risks(docs)
    signals, insights = analyze_communications(docs)
    scope_changes = ScopePlanningEngine.detect_scope_changes(docs)
    alerts = generate_alerts(risks, signals, scope_changes, insights)
    assert alerts, "Should generate at least one alert"
    severities = {a.severity for a in alerts}
    assert severities.issubset(set(AlertSeverity)), "All severities should be valid AlertSeverity values"
    # Alerts should be sorted: critical first
    order = {AlertSeverity.critical: 0, AlertSeverity.high: 1, AlertSeverity.medium: 2, AlertSeverity.low: 3}
    alert_order = [order[a.severity] for a in alerts]
    assert alert_order == sorted(alert_order), "Alerts should be sorted by severity"


def test_decision_support():
    docs = sample_docs()
    risks = RiskEngine().identify_risks(docs)
    signals, insights = analyze_communications(docs)
    scope_changes = ScopePlanningEngine.detect_scope_changes(docs)
    alerts = generate_alerts(risks, signals, scope_changes, insights)

    from copilot.models import ProjectState
    state = ProjectState(project_id="T1", project_name="Test", risks=risks, alerts=alerts)
    scenarios = evaluate_scenarios(risks, alerts)
    tradeoffs = perform_tradeoff_analysis(state)
    # Scenarios should be produced when schedule/resource/technical risks exist
    assert isinstance(scenarios, list)
    assert isinstance(tradeoffs, list)


def test_knowledge_store():
    store = KnowledgeStore()
    lessons = store.all_lessons()
    assert len(lessons) >= 5, "Seed knowledge base should have at least 5 lessons"
    results = store.search("schedule delay mitigation")
    assert results, "Search should return results"
    assert results[0].relevance_score > 0


def test_full_pipeline():
    docs = sample_docs()
    state = run_pipeline("TEST-001", "Test Project", docs)
    assert state.project_id == "TEST-001"
    assert state.scope_statement is not None
    assert len(state.wbs) >= 6
    assert state.risks
    assert state.communication_signals
    assert state.stakeholder_insights
    assert state.recommendations
    assert state.alerts
    assert state.scenarios is not None
    assert state.lessons_learned is not None
    assert isinstance(state.metadata.get("risk_count"), int)
