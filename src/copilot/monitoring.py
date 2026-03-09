from __future__ import annotations

from .models import CommunicationSignal, RiskItem


def generate_alerts(risks: list[RiskItem], signals: list[CommunicationSignal]) -> list[str]:
    alerts: list[str] = []

    for risk in risks:
        if risk.severity_score >= 0.5:
            alerts.append(f"High risk alert: {risk.risk_id} ({risk.category.value}) severity={risk.severity_score}")

    for signal in signals:
        if signal.severity == "high":
            alerts.append(f"Communication alert: {signal.signal_type} in {signal.source_doc_id}")

    return alerts
