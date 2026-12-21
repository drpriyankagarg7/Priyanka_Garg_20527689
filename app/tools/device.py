"""Read-only device and authentication evidence tool."""

from __future__ import annotations

from app.core.models import EvidenceItem
from app.tools._evidence import fetch


def get_device_auth(transaction_id: str) -> EvidenceItem:
    return fetch(
        "device_auth",
        f"SRC-DEV-{transaction_id}",
        transaction_id=transaction_id,
    )
