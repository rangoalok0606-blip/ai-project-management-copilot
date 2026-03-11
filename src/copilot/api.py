from __future__ import annotations

import dataclasses
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .knowledge import KnowledgeStore
from .main import _knowledge_store, run_pipeline
from .models import DocumentType, IngestedDocument


# ---------------------------------------------------------------------------
# Request / Response schemas (Pydantic)
# ---------------------------------------------------------------------------

class DocumentIn(BaseModel):
    doc_id: str
    doc_type: DocumentType
    source: str
    text: str


class AnalyzeRequest(BaseModel):
    project_id: str = Field(min_length=1)
    project_name: str = Field(min_length=1)
    documents: List[DocumentIn] = Field(default_factory=list)


class FeedbackIn(BaseModel):
    recommendation_id: str
    strategy: str
    success: bool


class KnowledgeAddIn(BaseModel):
    lesson_id: str
    title: str
    description: str
    category: str
    outcome: str
    tags: List[str] = Field(default_factory=list)
    project_ref: str = ""


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _to_dict(obj: Any) -> Any:
    """Recursively convert dataclasses and enums to JSON-serialisable dicts."""
    if dataclasses.is_dataclass(obj) and not isinstance(obj, type):
        return {k: _to_dict(v) for k, v in dataclasses.asdict(obj).items()}
    if isinstance(obj, list):
        return [_to_dict(i) for i in obj]
    if isinstance(obj, dict):
        return {k: _to_dict(v) for k, v in obj.items()}
    # Enums, datetimes, primitives
    if hasattr(obj, "value"):
        return obj.value
    if hasattr(obj, "isoformat"):
        return obj.isoformat()
    return obj


# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------

app = FastAPI(
    title="AI Project Management Copilot",
    description="AI-powered project management assistant covering scope, risk, communications and decision support.",
    version="2.0.0",
)

# Static files — serve frontend dashboard
_STATIC_DIR = Path(__file__).parent.parent.parent / "static"
if _STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(_STATIC_DIR)), name="static")


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@app.get("/", response_class=HTMLResponse, include_in_schema=False)
def root():
    index = _STATIC_DIR / "index.html"
    if index.exists():
        return FileResponse(str(index))
    return HTMLResponse(
        "<h2>AI Project Management Copilot API</h2>"
        "<p>Visit <a href='/docs'>/docs</a> for the interactive API.</p>"
    )


@app.get("/health", tags=["System"])
def health() -> Dict[str, str]:
    """Health check."""
    return {"status": "ok", "version": "2.0.0"}


@app.post("/analyze", tags=["Core Pipeline"])
def analyze_project(request: AnalyzeRequest) -> Dict:
    """
    Run the full AI pipeline on a set of project documents.
    Returns scope statement, WBS, risk register, stakeholder insights, recommendations, scenarios and alerts.
    """
    docs = [
        IngestedDocument(
            doc_id=d.doc_id,
            doc_type=d.doc_type,
            source=d.source,
            text=d.text,
        )
        for d in request.documents
    ]
    state = run_pipeline(request.project_id, request.project_name, docs)
    return _to_dict(state)


@app.get("/projects/{project_id}/scope", tags=["Scope"])
def get_scope(project_id: str, project_name: str = Query(default="Project"), text: str = Query(default="")) -> Dict:
    """Generate scope statement and WBS from ad-hoc text input."""
    from .ingestion import extract_project_info
    from .scope_engine import ScopePlanningEngine
    from .models import IngestedDocument, DocumentType
    docs = [IngestedDocument(doc_id="inline", doc_type=DocumentType.plain_text, source="user", text=text)] if text else []
    info = extract_project_info(docs)
    scope = ScopePlanningEngine.generate_scope_statement(info)
    wbs = ScopePlanningEngine.generate_wbs(info)
    return {"scope_statement": _to_dict(scope), "wbs": _to_dict(wbs)}


@app.post("/risks/analyze", tags=["Risk"])
def analyze_risks(request: AnalyzeRequest) -> Dict:
    """Run risk identification only and return ranked risk register."""
    from .risk_engine import RiskEngine
    docs = [IngestedDocument(doc_id=d.doc_id, doc_type=d.doc_type, source=d.source, text=d.text)
            for d in request.documents]
    engine = RiskEngine()
    risks = engine.identify_risks(docs)
    risk_matrix = _build_risk_matrix(risks)
    return {"risks": _to_dict(risks), "risk_matrix": risk_matrix}


def _build_risk_matrix(risks) -> List[Dict]:
    """Build a probability/impact grid for the risk heat map."""
    matrix = []
    for r in risks:
        matrix.append({
            "risk_id": r.risk_id,
            "category": r.category.value,
            "probability": r.probability,
            "impact": r.impact,
            "severity": r.severity_score,
            "level": r.risk_level.value,
            "x": round(r.probability * 4),   # 0-4 grid column
            "y": round(r.impact * 4),         # 0-4 grid row
        })
    return matrix


@app.post("/communications/analyze", tags=["Communications"])
def analyze_communications_endpoint(request: AnalyzeRequest) -> Dict:
    """Analyse communication documents for signals and stakeholder sentiment."""
    from .communication import analyze_communications
    docs = [IngestedDocument(doc_id=d.doc_id, doc_type=d.doc_type, source=d.source, text=d.text)
            for d in request.documents]
    signals, insights = analyze_communications(docs)
    return {"signals": _to_dict(signals), "stakeholder_insights": _to_dict(insights)}


@app.post("/feedback", tags=["Learning"])
def record_feedback(feedback: FeedbackIn) -> Dict[str, str]:
    """Record outcome feedback to improve recommendation confidence scores."""
    from .main import _recommendation_engine
    _recommendation_engine.record_feedback(
        feedback.recommendation_id,
        feedback.strategy,
        feedback.success,
    )
    return {"status": "feedback recorded", "recommendation_id": feedback.recommendation_id}


@app.get("/knowledge/search", tags=["Knowledge"])
def search_knowledge(q: str = Query(min_length=2, description="Search query"), top_k: int = Query(default=5, ge=1, le=20)) -> Dict:
    """Search the lessons-learned knowledge base."""
    results = _knowledge_store.search(q, top_k=top_k)
    return {"query": q, "results": _to_dict(results)}


@app.get("/knowledge/lessons", tags=["Knowledge"])
def list_lessons() -> Dict:
    """Return all lessons learned in the knowledge base."""
    return {"lessons": _to_dict(_knowledge_store.all_lessons())}


@app.post("/knowledge/lessons", tags=["Knowledge"])
def add_lesson(item: KnowledgeAddIn) -> Dict[str, str]:
    """Add a new lesson learned to the knowledge base."""
    from .models import LessonLearned
    _knowledge_store.add_lesson(LessonLearned(
        lesson_id=item.lesson_id,
        title=item.title,
        description=item.description,
        category=item.category,
        outcome=item.outcome,
        tags=item.tags,
        project_ref=item.project_ref,
    ))
    return {"status": "lesson added", "lesson_id": item.lesson_id}


@app.get("/alerts", tags=["Monitoring"])
def get_alerts(
    project_id: str = Query(default=""),
    project_name: str = Query(default="Demo Project"),
    severity: Optional[str] = Query(default=None, description="Filter: critical|high|medium|low"),
) -> Dict:
    """Return current alerts for a project (uses demo data if no docs provided)."""
    from .models import IngestedDocument, DocumentType
    demo_text = (
        "There is a significant delay in the payment module. Budget overrun is likely. "
        "The sponsor is frustrated and escalating. Change request received for new reporting feature."
    )
    docs = [IngestedDocument(doc_id="demo", doc_type=DocumentType.email, source="PM", text=demo_text)]
    state = run_pipeline(project_id or "demo", project_name, docs)
    alerts = state.alerts
    if severity:
        alerts = [a for a in alerts if a.severity.value == severity]
    return {"alerts": _to_dict(alerts), "count": len(alerts)}

