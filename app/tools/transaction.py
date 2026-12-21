"""Read-only transaction and location evidence tools."""

from __future__ import annotations

from app.core.models import EvidenceItem
from app.tools._evidence import fetch


def get_transaction_details(transaction_id: str) -> EvidenceItem:
    return fetch(
        "transaction",
        f"SRC-TXN-{transaction_id}",
        transaction_id=transaction_id,
    )


def get_location_evidence(transaction_id: str) -> EvidenceItem:
    return fetch(
        "location",
        f"SRC-LOC-{transaction_id}",
        transaction_id=transaction_id,
    )
