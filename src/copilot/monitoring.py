from __future__ import annotations

from typing import List

from .models import (
    Alert,
    AlertSeverity,
    CommunicationSignal,
    RiskItem,
    ScopeChangeSignal,
    StakeholderInsight,
)


def generate_alerts(
    risks: List[RiskItem],
    signals: List[CommunicationSignal],
    scope_signals: List[ScopeChangeSignal],
    stakeholder_insights: List[StakeholderInsight],
) -> List[Alert]:
    alerts: List[Alert] = []
    idx = 1

    # --- Risk alerts ---
    for risk in risks:
        if risk.severity_score >= 0.6:
            sev = AlertSeverity.critical if risk.severity_score >= 0.75 else AlertSeverity.high
            alerts.append(Alert(
                alert_id=f"ALT-{idx:03}",
                severity=sev,
                category="risk",
                title=f"{risk.risk_level.value.upper()} Risk: {risk.category.value.replace('_', ' ').title()}",
                message=(
                    f"{risk.risk_id} — {risk.description} "
                    f"(Probability: {risk.probability:.0%}, Impact: {risk.impact:.0%}, "
                    f"Severity: {risk.severity_score:.2f})"
                ),
                source=risk.detection_source,
                recommended_action=risk.mitigation_strategies[0] if risk.mitigation_strategies else "Assign risk owner and define mitigation plan",
            ))
            idx += 1
        elif risk.severity_score >= 0.3:
            alerts.append(Alert(
                alert_id=f"ALT-{idx:03}",
                severity=AlertSeverity.medium,
                category="risk",
                title=f"Medium Risk: {risk.category.value.replace('_', ' ').title()}",
                message=f"{risk.risk_id} — {risk.description} (Severity: {risk.severity_score:.2f})",
                source=risk.detection_source,
                recommended_action="Monitor and review at next project checkpoint",
            ))
            idx += 1

    # --- Communication alerts ---
    for sig in signals:
        if sig.severity in (AlertSeverity.high, AlertSeverity.critical):
            alerts.append(Alert(
                alert_id=f"ALT-{idx:03}",
                severity=sig.severity,
                category="communication",
                title=f"Communication Alert: {sig.signal_type.value.replace('_', ' ').title()}",
                message=sig.message,
                source=sig.source_doc_id,
                recommended_action=sig.recommended_action,
            ))
            idx += 1

    # --- Scope change alerts ---
    for sc in scope_signals:
        if sc.severity in (AlertSeverity.high, AlertSeverity.critical):
            alerts.append(Alert(
                alert_id=f"ALT-{idx:03}",
                severity=sc.severity,
                category="scope",
                title="Scope Change Detected",
                message=f"{sc.description} (source: {sc.source_doc_id})",
                source=sc.source_doc_id,
                recommended_action=sc.recommended_action,
            ))
            idx += 1

    # --- Stakeholder alerts ---
    for si in stakeholder_insights:
        if si.sentiment.value == "negative" and si.influence_level == "high":
            alerts.append(Alert(
                alert_id=f"ALT-{idx:03}",
                severity=AlertSeverity.high,
                category="stakeholder",
                title=f"High-Influence Stakeholder Dissatisfaction: {si.stakeholder}",
                message=(
                    f"{si.stakeholder} shows negative sentiment (score {si.sentiment_score:+.2f}). "
                    f"Engagement: {si.engagement_level}. Concerns: {', '.join(si.key_concerns[:3]) or 'not specified'}."
                ),
                source=si.stakeholder,
                recommended_action="Arrange one-on-one meeting and address concerns directly",
            ))
            idx += 1
        elif si.engagement_level == "disengaged" and si.influence_level in ("high", "medium"):
            alerts.append(Alert(
                alert_id=f"ALT-{idx:03}",
                severity=AlertSeverity.medium,
                category="stakeholder",
                title=f"Low Stakeholder Engagement: {si.stakeholder}",
                message=f"{si.stakeholder} appears disengaged (communication frequency: {si.communication_frequency}).",
                source=si.stakeholder,
                recommended_action="Increase communication touchpoints and confirm ongoing commitment",
            ))
            idx += 1

    # Sort: critical first, then high, medium, low
    _order = {AlertSeverity.critical: 0, AlertSeverity.high: 1, AlertSeverity.medium: 2, AlertSeverity.low: 3}
    alerts.sort(key=lambda a: _order.get(a.severity, 99))
    return alerts
