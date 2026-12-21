"""Read-only customer dispute-history evidence tool."""

from __future__ import annotations

from app.core.models import EvidenceItem
from app.tools._evidence import fetch


def get_dispute_history(customer_id: str) -> EvidenceItem:
    return fetch(
        "dispute_history",
        f"SRC-HIST-{customer_id}",
        customer_id=customer_id,
    )
