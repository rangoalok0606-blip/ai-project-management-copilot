from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional


# ---------------------------------------------------------------------------
# Enumerations
# ---------------------------------------------------------------------------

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


class RiskCategory(str, Enum):
    technical = "technical"
    schedule = "schedule"
    financial = "financial"
    resource = "resource"
    stakeholder = "stakeholder"
    compliance = "compliance"
    external = "external_environmental"


class RiskLevel(str, Enum):
    critical = "critical"
    high = "high"
    medium = "medium"
    low = "low"


class Sentiment(str, Enum):
    positive = "positive"
    neutral = "neutral"
    negative = "negative"


class SignalType(str, Enum):
    scope_change = "scope_change"
    escalation = "escalation"
    delay = "delay"
    resource_shortage = "resource_shortage"
    stakeholder_dissatisfaction = "stakeholder_dissatisfaction"
    budget_overrun = "budget_overrun"
    conflict = "conflict"


class AlertSeverity(str, Enum):
    critical = "critical"
    high = "high"
    medium = "medium"
    low = "low"


# ---------------------------------------------------------------------------
# Core input models
# ---------------------------------------------------------------------------

@dataclass
class IngestedDocument:
    doc_id: str
    doc_type: DocumentType
    source: str
    text: str
    timestamp: datetime = field(default_factory=datetime.utcnow)


# ---------------------------------------------------------------------------
# Extracted info
# ---------------------------------------------------------------------------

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
    budget_info: List[str] = field(default_factory=list)
    timeline_info: List[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Scope models
# ---------------------------------------------------------------------------

@dataclass
class ScopeStatement:
    project_justification: str
    product_scope_description: str
    project_deliverables: List[str]
    project_boundaries: str
    out_of_scope: List[str]
    assumptions: List[str]
    constraints: List[str]
    acceptance_criteria: List[str]


@dataclass
class WBSNode:
    id: str
    name: str
    level: int = 0
    parent_id: Optional[str] = None
    dependencies: List[str] = field(default_factory=list)
    estimated_effort: str = ""
    description: str = ""


@dataclass
class ScopeChangeSignal:
    signal_id: str
    description: str
    source_doc_id: str
    detected_text: str
    impact_areas: List[str]
    recommended_action: str
    severity: AlertSeverity = AlertSeverity.medium


# ---------------------------------------------------------------------------
# Risk models
# ---------------------------------------------------------------------------

@dataclass
class RiskItem:
    risk_id: str
    description: str
    category: RiskCategory
    trigger_indicators: List[str]
    detection_source: str
    probability: float          # 0-1
    impact: float               # 0-1
    severity_score: float       # probability * impact
    risk_level: RiskLevel = RiskLevel.medium
    priority_rank: Optional[int] = None
    mitigation_strategies: List[str] = field(default_factory=list)
    avoidance_actions: List[str] = field(default_factory=list)
    transfer_options: List[str] = field(default_factory=list)
    monitoring_actions: List[str] = field(default_factory=list)
    owner: str = "TBD"
    status: str = "open"


# ---------------------------------------------------------------------------
# Communication & stakeholder models
# ---------------------------------------------------------------------------

@dataclass
class CommunicationSignal:
    signal_type: SignalType
    severity: AlertSeverity
    message: str
    source_doc_id: str
    detected_keywords: List[str] = field(default_factory=list)
    recommended_action: str = ""


@dataclass
class StakeholderInsight:
    stakeholder: str
    sentiment: Sentiment
    sentiment_score: float      # -1 to +1
    influence_level: str        # high / medium / low
    engagement_level: str       # active / passive / disengaged
    communication_frequency: str
    key_concerns: List[str] = field(default_factory=list)
    notes: str = ""


# ---------------------------------------------------------------------------
# Decision & recommendation models
# ---------------------------------------------------------------------------

@dataclass
class DecisionRecommendation:
    recommendation_id: str
    recommendation: str
    rationale: str
    expected_impact: str
    confidence: float           # 0-1
    risk_ids: List[str] = field(default_factory=list)
    trade_offs: List[str] = field(default_factory=list)
    alternatives: List[str] = field(default_factory=list)
    priority: str = "medium"


@dataclass
class ScenarioEvaluation:
    scenario: str
    description: str
    probability: float
    impact_score: float
    recommended_response: str
    affected_risks: List[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Knowledge models
# ---------------------------------------------------------------------------

@dataclass
class LessonLearned:
    lesson_id: str
    title: str
    description: str
    category: str
    outcome: str
    tags: List[str] = field(default_factory=list)
    project_ref: str = ""


@dataclass
class KnowledgeSearchResult:
    lesson_id: str
    title: str
    description: str
    relevance_score: float
    tags: List[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Alert model
# ---------------------------------------------------------------------------

@dataclass
class Alert:
    alert_id: str
    severity: AlertSeverity
    category: str
    title: str
    message: str
    source: str
    recommended_action: str = ""
    timestamp: datetime = field(default_factory=datetime.utcnow)


# ---------------------------------------------------------------------------
# Aggregate project state
# ---------------------------------------------------------------------------

@dataclass
class ProjectState:
    project_id: str
    project_name: str
    ingested_docs: List[IngestedDocument] = field(default_factory=list)
    extracted_info: ExtractedProjectInfo = field(default_factory=ExtractedProjectInfo)
    scope_statement: Optional[ScopeStatement] = None
    wbs: List[WBSNode] = field(default_factory=list)
    scope_change_signals: List[ScopeChangeSignal] = field(default_factory=list)
    risks: List[RiskItem] = field(default_factory=list)
    communication_signals: List[CommunicationSignal] = field(default_factory=list)
    stakeholder_insights: List[StakeholderInsight] = field(default_factory=list)
    recommendations: List[DecisionRecommendation] = field(default_factory=list)
    scenarios: List[ScenarioEvaluation] = field(default_factory=list)
    alerts: List[Alert] = field(default_factory=list)
    lessons_learned: List[LessonLearned] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.utcnow)
