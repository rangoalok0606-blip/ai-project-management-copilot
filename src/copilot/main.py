from __future__ import annotations

from .communication import analyze_communications
from .decision_support import evaluate_scenarios, perform_tradeoff_analysis
from .ingestion import extract_project_info
from .knowledge import KnowledgeStore
from .models import IngestedDocument, LessonLearned, ProjectState
from .monitoring import generate_alerts
from .recommendation import RecommendationEngine
from .risk_engine import RiskEngine
from .scope_engine import ScopePlanningEngine

# Module-level singletons (persist across requests in a single process)
_risk_engine = RiskEngine()
_recommendation_engine = RecommendationEngine()
_knowledge_store = KnowledgeStore()


def run_pipeline(
    project_id: str,
    project_name: str,
    documents: list[IngestedDocument],
) -> ProjectState:
    """Full end-to-end pipeline: ingest → scope → risk → comms → recommend → monitor."""

    # 1. NLP extraction
    info = extract_project_info(documents)

    # 2. Scope planning
    scope_statement = ScopePlanningEngine.generate_scope_statement(info)
    wbs = ScopePlanningEngine.generate_wbs(info)
    scope_change_signals = ScopePlanningEngine.detect_scope_changes(documents)

    # 3. Risk identification
    risks = _risk_engine.identify_risks(documents)

    # 4. Communication & stakeholder analysis
    comm_signals, stakeholder_insights = analyze_communications(documents)

    # 5. Recommendations
    recommendations = _recommendation_engine.recommend(risks)

    # 6. Monitoring & alerts (needs all inputs)
    state_partial = ProjectState(
        project_id=project_id,
        project_name=project_name,
        ingested_docs=documents,
        extracted_info=info,
        scope_statement=scope_statement,
        wbs=wbs,
        scope_change_signals=scope_change_signals,
        risks=risks,
        communication_signals=comm_signals,
        stakeholder_insights=stakeholder_insights,
        recommendations=recommendations,
    )
    alerts = generate_alerts(risks, comm_signals, scope_change_signals, stakeholder_insights)
    state_partial.alerts = alerts

    # 7. Decision support — scenario evaluation and trade-off analysis
    scenarios = evaluate_scenarios(risks, alerts)
    tradeoff_recs = perform_tradeoff_analysis(state_partial)
    all_recommendations = recommendations + tradeoff_recs

    # 8. Knowledge retrieval — find relevant lessons learned
    query = " ".join(
        info.objectives[:2] + info.deliverables[:2] + [r.category.value for r in risks[:3]]
    )
    lessons_raw = _knowledge_store.search(query, top_k=4)
    # Convert search results back to LessonLearned for storage
    lessons = [
        LessonLearned(
            lesson_id=r.lesson_id,
            title=r.title,
            description=r.description,
            category="retrieved",
            outcome="",
            tags=r.tags,
        )
        for r in lessons_raw
    ]

    return ProjectState(
        project_id=project_id,
        project_name=project_name,
        ingested_docs=documents,
        extracted_info=info,
        scope_statement=scope_statement,
        wbs=wbs,
        scope_change_signals=scope_change_signals,
        risks=risks,
        communication_signals=comm_signals,
        stakeholder_insights=stakeholder_insights,
        recommendations=all_recommendations,
        scenarios=scenarios,
        alerts=alerts,
        lessons_learned=lessons,
        metadata={
            "doc_count": len(documents),
            "risk_count": len(risks),
            "alert_count": len(alerts),
            "scope_change_count": len(scope_change_signals),
            "recommendation_count": len(all_recommendations),
        },
    )
