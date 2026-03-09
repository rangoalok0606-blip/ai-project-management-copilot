from __future__ import annotations

from fastapi import FastAPI
from pydantic import BaseModel, Field

from .main import run_pipeline
from .models import DocumentType, IngestedDocument


class IngestedDocumentRequest(BaseModel):
    doc_id: str
    doc_type: DocumentType
    source: str
    text: str


class AnalyzeRequest(BaseModel):
    project_id: str = Field(min_length=1)
    project_name: str = Field(min_length=1)
    documents: list[IngestedDocumentRequest] = Field(default_factory=list)


app = FastAPI(title="AI Project Management Copilot")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/analyze")
def analyze_project(request: AnalyzeRequest) -> dict:
    docs = [
        IngestedDocument(
            doc_id=d.doc_id,
            doc_type=d.doc_type,
            source=d.source,
            text=d.text,
        )
        for d in request.documents
    ]
    result = run_pipeline(request.project_id, request.project_name, docs)
    return {
        "project_id": result.project_id,
        "project_name": result.project_name,
        "extracted_info": result.extracted_info.__dict__,
        "scope_statement": result.scope_statement.__dict__ if result.scope_statement else None,
        "wbs": [n.__dict__ for n in result.wbs],
        "risks": [r.__dict__ for r in result.risks],
        "communication_signals": [s.__dict__ for s in result.communication_signals],
        "stakeholder_insights": [s.__dict__ for s in result.stakeholder_insights],
        "recommendations": [r.__dict__ for r in result.recommendations],
        "metadata": result.metadata,
    }
