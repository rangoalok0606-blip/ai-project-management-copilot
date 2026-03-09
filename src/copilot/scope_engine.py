from __future__ import annotations

import re
from typing import List

from .models import (
    AlertSeverity,
    ExtractedProjectInfo,
    IngestedDocument,
    ScopeChangeSignal,
    ScopeStatement,
    WBSNode,
)


_SCOPE_CHANGE_PATTERNS = [
    (r"change\s+request", "Change request detected — formal scope change process required"),
    (r"add(?:ing)?\s+(?:a\s+)?(?:new\s+)?feature", "New feature addition detected — impacts scope baseline"),
    (r"scope\s+(?:change|creep|expansion|modification)", "Explicit scope change language detected"),
    (r"want(?:s)?\s+(?:us\s+)?to\s+also", "Additive request detected — potential scope expansion"),
    (r"(?:expand|extend|widen|increase)\s+(?:the\s+)?scope", "Scope expansion request detected"),
    (r"original(?:ly)?\s+(?:not|wasn't|wasn't)\s+(?:in|included)", "Item outside original scope raised"),
    (r"can\s+we\s+(?:also|add|include)", "Addition request in communication — evaluate scope impact"),
]


class ScopePlanningEngine:

    @staticmethod
    def generate_scope_statement(info: ExtractedProjectInfo) -> ScopeStatement:
        objectives = info.objectives or ["Deliver business value through project execution"]
        deliverables = info.deliverables or ["Defined project outputs"]
        assumptions = info.assumptions or ["Required resources will be available as planned"]
        constraints = info.constraints or ["Project is constrained by approved budget and schedule"]
        timeline = info.timeline_info
        budget = info.budget_info

        justification_parts = list(objectives)
        if budget:
            justification_parts.append(f"Budget context: {'; '.join(budget[:2])}.")
        if timeline:
            justification_parts.append(f"Timeline: {'; '.join(timeline[:2])}.")

        deliverable_desc = "; ".join(deliverables)
        out_of_scope = [
            "Enhancements not listed in approved deliverables",
            "Post-launch support beyond agreed warranty period",
            "Third-party system changes not controlled by this project",
        ]

        acceptance = []
        for d in deliverables:
            acceptance.append(f"{d} — reviewed and signed-off by relevant stakeholders")
        acceptance.append("All deliverables pass defined quality gates before closure")

        return ScopeStatement(
            project_justification=" ".join(justification_parts),
            product_scope_description=(
                f"This project will deliver: {deliverable_desc}. "
                "The solution must satisfy all stated requirements and acceptance criteria."
            ),
            project_deliverables=deliverables,
            project_boundaries=f"In scope: {deliverable_desc}.",
            out_of_scope=out_of_scope,
            assumptions=assumptions,
            constraints=constraints,
            acceptance_criteria=acceptance,
        )

    @staticmethod
    def generate_wbs(info: ExtractedProjectInfo) -> list[WBSNode]:
        deliverables = info.deliverables or ["Project Delivery"]
        nodes: list[WBSNode] = []

        # Level 0 — root
        nodes.append(WBSNode(id="0", name="Project Root", level=0, description="Top-level project node"))

        # Level 1 — management and deliverable work packages
        nodes.append(WBSNode(id="1", name="Project Management", level=1, parent_id="0",
                             description="Overall project governance and control"))
        nodes.append(WBSNode(id="1.1", name="Project Initiation", level=2, parent_id="1",
                             estimated_effort="1 week", description="Charter, kick-off, stakeholder register"))
        nodes.append(WBSNode(id="1.2", name="Planning & Scheduling", level=2, parent_id="1",
                             dependencies=["1.1"], estimated_effort="2 weeks",
                             description="WBS, schedule baseline, resource plan"))
        nodes.append(WBSNode(id="1.3", name="Monitoring & Controlling", level=2, parent_id="1",
                             dependencies=["1.2"], estimated_effort="Ongoing",
                             description="Progress tracking, change control, reporting"))
        nodes.append(WBSNode(id="1.4", name="Project Closure", level=2, parent_id="1",
                             estimated_effort="1 week", description="Lessons learned, handover, formal close"))

        for idx, deliverable in enumerate(deliverables, start=2):
            pid = str(idx)
            short = re.sub(r"\s+", " ", deliverable[:50]).strip()
            nodes.append(WBSNode(id=pid, name=short, level=1, parent_id="0",
                                 dependencies=["1.2"],
                                 description=f"Work package for: {short}"))
            nodes.append(WBSNode(id=f"{pid}.1", name=f"Requirements — {short}", level=2,
                                 parent_id=pid, dependencies=["1.2"],
                                 estimated_effort="1-2 weeks",
                                 description="Gather and document detailed requirements"))
            nodes.append(WBSNode(id=f"{pid}.2", name=f"Design — {short}", level=2,
                                 parent_id=pid, dependencies=[f"{pid}.1"],
                                 estimated_effort="1-2 weeks",
                                 description="Architecture and detailed design specification"))
            nodes.append(WBSNode(id=f"{pid}.3", name=f"Build — {short}", level=2,
                                 parent_id=pid, dependencies=[f"{pid}.2"],
                                 estimated_effort="3-6 weeks",
                                 description="Development and unit testing"))
            nodes.append(WBSNode(id=f"{pid}.4", name=f"Test & QA — {short}", level=2,
                                 parent_id=pid, dependencies=[f"{pid}.3"],
                                 estimated_effort="1-2 weeks",
                                 description="Integration, system and acceptance testing"))
            nodes.append(WBSNode(id=f"{pid}.5", name=f"Deploy — {short}", level=2,
                                 parent_id=pid, dependencies=[f"{pid}.4"],
                                 estimated_effort="1 week",
                                 description="Release to production / handover to operations"))

        return nodes

    @staticmethod
    def detect_scope_changes(documents: List[IngestedDocument]) -> list[ScopeChangeSignal]:
        signals: list[ScopeChangeSignal] = []
        signal_idx = 1
        for doc in documents:
            text = doc.text
            for pattern, description in _SCOPE_CHANGE_PATTERNS:
                for m in re.finditer(pattern, text, flags=re.IGNORECASE):
                    start = max(0, m.start() - 40)
                    end = min(len(text), m.end() + 80)
                    snippet = text[start:end].replace("\n", " ").strip()
                    severity = (
                        AlertSeverity.high
                        if any(w in description.lower() for w in ["formal", "explicit", "expansion"])
                        else AlertSeverity.medium
                    )
                    signals.append(ScopeChangeSignal(
                        signal_id=f"SC-{signal_idx:03}",
                        description=description,
                        source_doc_id=doc.doc_id,
                        detected_text=snippet,
                        impact_areas=["scope baseline", "schedule", "budget"],
                        recommended_action="Raise formal change request; perform impact analysis before implementation",
                        severity=severity,
                    ))
                    signal_idx += 1
        return signals
