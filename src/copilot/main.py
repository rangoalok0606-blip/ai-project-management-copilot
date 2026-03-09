from __future__ import annotations

from .communication import analyze_communications
from .ingestion import extract_project_info
from .models import IngestedDocument, ProjectState
from .monitoring import generate_alerts
from .recommendation import RecommendationEngine
from .risk_engine import RiskEngine
from .scope_engine import ScopePlanningEngine

risk_engine = RiskEngine()
recommendation_engine = RecommendationEngine()


def run_pipeline(project_id: str, project_name: str, documents: list[IngestedDocument]) -> ProjectState:
    info = extract_project_info(documents)
    scope_statement = ScopePlanningEngine.generate_scope_statement(info)
    wbs = ScopePlanningEngine.generate_wbs(info)
    risks = risk_engine.identify_risks(documents)
    comm_signals, stakeholder_insights = analyze_communications(documents)
    recommendations = recommendation_engine.recommend(risks)
    alerts = generate_alerts(risks, comm_signals)

    return ProjectState(
        project_id=project_id,
        project_name=project_name,
        ingested_docs=documents,
        extracted_info=info,
        scope_statement=scope_statement,
        wbs=wbs,
        risks=risks,
        communication_signals=comm_signals,
        stakeholder_insights=stakeholder_insights,
        recommendations=recommendations,
        lessons_learned=[],
        metadata={"alerts": " | ".join(alerts)},
    )
