from __future__ import annotations

from .models import ExtractedProjectInfo, ScopeStatement, WBSNode


class ScopePlanningEngine:
    @staticmethod
    def generate_scope_statement(info: ExtractedProjectInfo) -> ScopeStatement:
        objectives = info.objectives or ["Deliver business value through project execution"]
        deliverables = info.deliverables or ["Defined project outputs"]
        assumptions = info.assumptions or ["Required resources will be available"]
        constraints = info.constraints or ["Budget and schedule constraints apply"]

        return ScopeStatement(
            project_justification="; ".join(objectives),
            product_scope_description="This project delivers: " + ", ".join(deliverables),
            project_deliverables=deliverables,
            project_boundaries="In scope: listed deliverables; Out of scope: unspecified enhancements.",
            assumptions=assumptions,
            constraints=constraints,
            acceptance_criteria=[f"{d} is reviewed and approved by stakeholders" for d in deliverables],
        )

    @staticmethod
    def generate_wbs(info: ExtractedProjectInfo) -> list[WBSNode]:
        deliverables = info.deliverables or ["Project Delivery"]
        nodes: list[WBSNode] = []

        nodes.append(WBSNode(id="1", name="Project Management"))
        nodes.append(WBSNode(id="1.1", name="Planning & Governance", parent_id="1"))

        for idx, deliverable in enumerate(deliverables, start=2):
            parent_id = str(idx)
            nodes.append(WBSNode(id=parent_id, name=deliverable, dependencies=["1.1"]))
            nodes.append(WBSNode(id=f"{parent_id}.1", name=f"Design {deliverable}", parent_id=parent_id, dependencies=["1.1"]))
            nodes.append(WBSNode(id=f"{parent_id}.2", name=f"Build {deliverable}", parent_id=parent_id, dependencies=[f"{parent_id}.1"]))
            nodes.append(WBSNode(id=f"{parent_id}.3", name=f"Validate {deliverable}", parent_id=parent_id, dependencies=[f"{parent_id}.2"]))

        return nodes
