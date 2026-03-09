from copilot.communication import analyze_communications
from copilot.ingestion import extract_project_info
from copilot.models import DocumentType, IngestedDocument
from copilot.monitoring import generate_alerts
from copilot.recommendation import RecommendationEngine
from copilot.risk_engine import RiskEngine
from copilot.scope_engine import ScopePlanningEngine


def sample_docs():
    return [
        IngestedDocument(
            doc_id="d1",
            doc_type=DocumentType.charter,
            source="Sponsor",
            text="Objectives: Launch MVP; Deliverables: Mobile app, API; Constraints: Budget cap",
        ),
        IngestedDocument(
            doc_id="d2",
            doc_type=DocumentType.email,
            source="Stakeholder A",
            text="Urgent escalation: schedule delay and resource shortage. add feature requested via change request",
        ),
    ]


def test_end_to_end_modules():
    docs = sample_docs()
    info = extract_project_info(docs)
    scope = ScopePlanningEngine.generate_scope_statement(info)
    wbs = ScopePlanningEngine.generate_wbs(info)
    risks = RiskEngine().identify_risks(docs)
    signals, stakeholder = analyze_communications(docs)
    recs = RecommendationEngine().recommend(risks)
    alerts = generate_alerts(risks, signals)

    assert scope.project_deliverables
    assert len(wbs) >= 4
    assert risks
    assert signals
    assert stakeholder
    assert recs
    assert alerts
