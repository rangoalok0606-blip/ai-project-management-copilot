from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional


class DocumentType(str, Enum):
    charter = "charter"
    scope = "scope"
    requirements = "requirements"
    meeting_transcript = "meeting_transcript"
    email = "email"
    report = "report"
    change_request = "change_request"
    risk_register = "risk_register"
    stakeholder_communication = "stakeholder_communication"
    plain_text = "plain_text"


@dataclass
class IngestedDocument:
    doc_id: str
    doc_type: DocumentType
    source: str
    text: str
    timestamp: datetime = field(default_factory=datetime.utcnow)


@dataclass
class ExtractedProjectInfo:
    objectives: List[str] = field(default_factory=list)
    deliverables: List[str] = field(default_factory=list)
    milestones: List[str] = field(default_factory=list)
    constraints: List[str] = field(default_factory=list)
    assumptions: List[str] = field(default_factory=list)
    stakeholders: List[str] = field(default_factory=list)
    resource_requirements: List[str] = field(default_factory=list)
    dependencies: List[str] = field(default_factory=list)


@dataclass
class ScopeStatement:
    project_justification: str
    product_scope_description: str
    project_deliverables: List[str]
    project_boundaries: str
    assumptions: List[str]
    constraints: List[str]
    acceptance_criteria: List[str]


@dataclass
class WBSNode:
    id: str
    name: str
    parent_id: Optional[str] = None
    dependencies: List[str] = field(default_factory=list)


class RiskCategory(str, Enum):
    technical = "technical"
    schedule = "schedule"
    financial = "financial"
    resource = "resource"
    stakeholder = "stakeholder"
    compliance = "compliance"
    external = "external_environmental"


@dataclass
class RiskItem:
    risk_id: str
    description: str
    category: RiskCategory
    trigger_indicators: List[str]
    detection_source: str
    probability: float
    impact: float
    severity_score: float
    priority_rank: Optional[int] = None
    mitigation_strategies: List[str] = field(default_factory=list)


@dataclass
class CommunicationSignal:
    signal_type: str
    severity: str
    message: str
    source_doc_id: str


@dataclass
class StakeholderInsight:
    stakeholder: str
    sentiment: str
    influence_level: str
    engagement_level: str
    notes: str


@dataclass
class DecisionRecommendation:
    recommendation: str
    rationale: str
    expected_impact: str
    confidence: float


@dataclass
class ProjectState:
    project_id: str
    project_name: str
    ingested_docs: List[IngestedDocument] = field(default_factory=list)
    extracted_info: ExtractedProjectInfo = field(default_factory=ExtractedProjectInfo)
    scope_statement: Optional[ScopeStatement] = None
    wbs: List[WBSNode] = field(default_factory=list)
    risks: List[RiskItem] = field(default_factory=list)
    communication_signals: List[CommunicationSignal] = field(default_factory=list)
    stakeholder_insights: List[StakeholderInsight] = field(default_factory=list)
    recommendations: List[DecisionRecommendation] = field(default_factory=list)
    lessons_learned: List[str] = field(default_factory=list)
    metadata: Dict[str, str] = field(default_factory=dict)
