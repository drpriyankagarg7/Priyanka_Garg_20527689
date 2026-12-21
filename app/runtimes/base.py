"""InvestigationRuntime interface + normalized InvestigationResult.

Both LangGraph and Google ADK implement this interface and return the
same normalized result (AGENTS.md section 3). A runtime can only ever
produce a recommendation -- finalization lives behind the human gate in
the API/core layer and is not importable from here.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Literal

from pydantic import BaseModel, Field

from app.agents.contracts import EvidenceBundle, RiskReport
from app.core.models import Case, Complaint, ExtractedFacts, Recommendation
from app.rag.retriever import PolicyRetrievalResult


class InvestigationResult(BaseModel):
    """Normalized output identical across both runtimes."""

    case_id: str
    facts: ExtractedFacts
    evidence: EvidenceBundle
    risk: RiskReport
    policy: PolicyRetrievalResult
    recommendation: Recommendation
    missing_evidence: list[str] = Field(default_factory=list)
    status: Literal["pending_human_review"] = "pending_human_review"


class InvestigationRuntime(ABC):
    """Interface implemented by both orchestration frameworks."""

    name: str

    @abstractmethod
    def investigate(self, case: Case, complaint: Complaint) -> InvestigationResult:
        """Run the shared investigation pipeline for one case.

        Must return a normalized InvestigationResult with
        human_review_required=True. Must never finalize a case.
        """
