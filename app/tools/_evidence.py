"""Shared helper: shape store records into EvidenceItem results.

Every tool returns a structured EvidenceItem -- an explicit
``status=unavailable`` result instead of raising or guessing when the
record or the store itself is unavailable (AGENTS.md: abstain, never
guess).
"""

from __future__ import annotations

from typing import Any, Optional

from app.core.models import EvidenceItem, EvidenceStatus
from app.tools import _store


def unavailable(source_id: str, evidence_type: str, error: str) -> EvidenceItem:
    return EvidenceItem(
        source_id=source_id,
        evidence_type=evidence_type,
        status=EvidenceStatus.UNAVAILABLE,
        data={"error": error, "unavailable": True},
    )


def fetch(
    evidence_type: str,
    source_id_hint: str,
    *,
    transaction_id: Optional[str] = None,
    customer_id: Optional[str] = None,
) -> EvidenceItem:
    try:
        record = _store.find_evidence(
            evidence_type, transaction_id=transaction_id, customer_id=customer_id
        )
    except _store.StoreUnavailableError as exc:
        return unavailable(source_id_hint, evidence_type, f"store outage: {exc}")
    if record is None:
        return unavailable(source_id_hint, evidence_type, "evidence record not found")
    return EvidenceItem.model_validate(record)
