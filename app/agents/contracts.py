"""Shared, framework-agnostic agent output contracts.

Both runtimes (LangGraph, Google ADK) orchestrate this logic and return
the same normalized shapes -- never duplicated per framework (AGENTS.md
section 3).
"""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field

from app.core.models import EvidenceItem


class EvidenceBundle(BaseModel):
    """Output of the Transaction and Device Evidence Agent."""

    transaction: Optional[EvidenceItem] = None
    device_auth: Optional[EvidenceItem] = None
    location: Optional[EvidenceItem] = None
    dispute_history: Optional[EvidenceItem] = None

    def items(self) -> list[EvidenceItem]:
        return [
            e
            for e in (self.transaction, self.device_auth, self.location, self.dispute_history)
            if e is not None
        ]

    def source_ids(self) -> list[str]:
        return [e.source_id for e in self.items()]

    def available_source_ids(self) -> list[str]:
        from app.core.models import EvidenceStatus

        return [
            e.source_id
            for e in self.items()
            if e.status == EvidenceStatus.AVAILABLE
        ]

    def unavailable(self) -> list[EvidenceItem]:
        from app.core.models import EvidenceStatus

        return [e for e in self.items() if e.status == EvidenceStatus.UNAVAILABLE]


class RiskReport(BaseModel):
    """Output of the Risk Indicator / Customer History Agent.

    Observed indicators, disputed history, contradictions and missing
    evidence only -- this contract has no fraud-verdict field.
    """

    observed_indicators: list[str] = Field(default_factory=list)
    contradictions: list[str] = Field(default_factory=list)
    missing_evidence: list[str] = Field(default_factory=list)
    prior_disputes: int = 0
    verified_confirmations: list[str] = Field(default_factory=list)
