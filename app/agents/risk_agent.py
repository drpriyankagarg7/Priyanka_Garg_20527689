"""Risk Indicator / Customer History Agent (shared logic).

Produces observed indicators, contradictions and missing evidence.
This module intentionally has no fraud-verdict output.
"""

from __future__ import annotations

from app.agents.contracts import EvidenceBundle, RiskReport
from app.core.models import Complaint, EvidenceStatus


def _data(item) -> dict:
    return item.data if item is not None else {}


def run(complaint: Complaint, evidence: EvidenceBundle) -> RiskReport:
    indicators: list[str] = []
    contradictions: list[str] = []
    missing: list[str] = []

    for item in evidence.unavailable():
        missing.append(f"{item.evidence_type}:{item.source_id}")

    device = _data(evidence.device_auth)
    if evidence.device_auth and evidence.device_auth.status == EvidenceStatus.AVAILABLE:
        if device.get("device_recognized") is False:
            indicators.append("unrecognized_device")
        auth_status = device.get("authentication_status")
        if auth_status in ("unconfirmed", "absent"):
            indicators.append(f"{auth_status}_authentication")
            missing.append("authentication_confirmation")

    location = _data(evidence.location)
    if evidence.location and evidence.location.status == EvidenceStatus.AVAILABLE:
        reported = location.get("customer_reported_location") or complaint.customer_reported_location
        associated = location.get("transaction_associated_location")
        if reported and associated and reported != associated:
            contradictions.append(
                f"location_mismatch: customer reported {reported}, "
                f"transaction associated with {associated}"
            )

    history = _data(evidence.dispute_history)
    prior = int(history.get("prior_disputes", 0) or 0)
    if prior > 0:
        indicators.append("prior_disputes")

    transaction = _data(evidence.transaction)
    if complaint.allegation_category.value == "duplicate" and transaction.get(
        "related_transaction_ids"
    ):
        indicators.append("possible_duplicate_settlement")

    return RiskReport(
        observed_indicators=indicators,
        contradictions=contradictions,
        missing_evidence=missing,
        prior_disputes=prior,
        verified_confirmations=history.get("verified_confirmations", []),
    )
