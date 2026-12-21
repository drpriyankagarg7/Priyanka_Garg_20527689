"""Transaction and Device Evidence Agent (shared logic).

Calls only allowlisted tools through the registry and carries forward
structured unavailable results as missing evidence -- never guesses.
"""

from __future__ import annotations

from app.agents.contracts import EvidenceBundle
from app.core.models import Case, Complaint
from app.tools.registry import call_tool


def run(case: Case, complaint: Complaint) -> EvidenceBundle:
    return EvidenceBundle(
        transaction=call_tool(
            "get_transaction_details", transaction_id=case.transaction_id
        ),
        device_auth=call_tool(
            "get_device_auth", transaction_id=case.transaction_id
        ),
        location=call_tool(
            "get_location_evidence", transaction_id=case.transaction_id
        ),
        dispute_history=call_tool(
            "get_dispute_history", customer_id=case.customer_id
        ),
    )
