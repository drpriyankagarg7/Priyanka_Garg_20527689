"""Banking Policy Retrieval Agent (shared logic).

Maps allegation + channel to the required policy scope and retrieves
cited passages -- or carries an explicit abstention as missing evidence.
"""

from __future__ import annotations

from app.agents.contracts import EvidenceBundle
from app.core.models import Complaint, EvidenceStatus
from app.rag.retriever import PolicyRetrievalResult, retrieve

_SECTION_BY_CATEGORY = {
    "unauthorized": "Unauthorized Transactions",
    "duplicate": "Duplicate Charges",
    "suspicious": "Suspicious Activity Review",
}
# Channels governed by policy sections that do not exist in the synthetic
# corpus must abstain (e.g. digital_transfer -> missing section).
_SECTION_BY_CHANNEL = {
    "digital_transfer": "Digital Transfer Disputes",
}


def required_section(complaint: Complaint, evidence: EvidenceBundle) -> str:
    transaction = evidence.transaction
    channel = (
        transaction.data.get("channel")
        if transaction and transaction.status == EvidenceStatus.AVAILABLE
        else None
    )
    return _SECTION_BY_CHANNEL.get(
        channel, _SECTION_BY_CATEGORY[complaint.allegation_category.value]
    )


def run(
    complaint: Complaint, evidence: EvidenceBundle, facts_summary: str = ""
) -> PolicyRetrievalResult:
    transaction = evidence.transaction
    channel = (
        transaction.data.get("channel", "")
        if transaction and transaction.status == EvidenceStatus.AVAILABLE
        else ""
    )
    query = (
        f"{complaint.allegation_category.value} {channel} "
        f"{facts_summary or complaint.text[:200]}"
    )
    return retrieve(
        query,
        required_document="FinTrust Card Dispute Handling Policy"
        if channel != "digital_transfer"
        else None,
        required_section=required_section(complaint, evidence),
    )
