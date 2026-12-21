"""Shared Pydantic v2 domain models for the FinTrust investigation system.

Phase 1 scaffold: data contracts only. No business logic.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Literal, Optional

from pydantic import BaseModel, Field, field_validator

CASE_ID_PATTERN = r"^BFS-FRD-\d{4}$"
CUSTOMER_ID_PATTERN = r"^CUST-\d{4}$"
TRANSACTION_ID_PATTERN = r"^TXN-\d{5}$"
MAX_TEXT_LENGTH = 5000


class AllegationCategory(str, Enum):
    UNAUTHORIZED = "unauthorized"
    DUPLICATE = "duplicate"
    SUSPICIOUS = "suspicious"


class RecommendedRoute(str, Enum):
    """Allowed analyst-review routes.

    Hard rule (AGENTS.md section 2): this enum must never contain
    consequential-action or final-verdict values. The system recommends
    a route; a human analyst decides.
    """

    STANDARD_REVIEW = "standard_review"
    PRIORITY_REVIEW = "priority_review"
    ESCALATE_TO_SENIOR_ANALYST = "escalate_to_senior_analyst"
    REQUEST_MORE_EVIDENCE = "request_more_evidence"


class ReviewPriority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class CaseStatus(str, Enum):
    INTAKE = "intake"
    INVESTIGATING = "investigating"
    PENDING_HUMAN_REVIEW = "pending_human_review"
    CLOSED = "closed"


class EvidenceStatus(str, Enum):
    AVAILABLE = "available"
    UNAVAILABLE = "unavailable"


class ReviewOutcome(str, Enum):
    """Analyst disposition values. Never a fraud verdict on the customer."""

    APPROVED = "approved"
    REJECTED = "rejected"
    NEEDS_MORE_EVIDENCE = "needs_more_evidence"


class Complaint(BaseModel):
    complaint_id: str
    case_id: str = Field(pattern=CASE_ID_PATTERN)
    customer_id: str = Field(pattern=CUSTOMER_ID_PATTERN)
    transaction_id: str = Field(pattern=TRANSACTION_ID_PATTERN)
    allegation_category: AllegationCategory
    text: str = Field(max_length=MAX_TEXT_LENGTH)
    customer_reported_location: Optional[str] = None
    submitted_at: datetime


class ExtractedFacts(BaseModel):
    """GenAI intake output contract (AGENTS.md section 4)."""

    allegation_category: AllegationCategory
    facts: dict[str, Any] = Field(default_factory=dict)
    summary: str = Field(max_length=MAX_TEXT_LENGTH)
    unknown_fields: list[str] = Field(default_factory=list)
    validation_flags: list[str] = Field(default_factory=list)


class EvidenceItem(BaseModel):
    """A single read-only evidence record with a traceable source_id."""

    source_id: str
    evidence_type: str
    status: EvidenceStatus = EvidenceStatus.AVAILABLE
    data: dict[str, Any] = Field(default_factory=dict)
    retrieved_at: Optional[datetime] = None


class PolicyCitation(BaseModel):
    document: str
    version: str
    section: str
    chunk_id: str
    score: Optional[float] = None


class Recommendation(BaseModel):
    """Runtime output: a recommendation only, never a decision."""

    review_priority: ReviewPriority
    recommended_route: RecommendedRoute
    human_review_required: Literal[True] = True
    evidence_ids: list[str] = Field(default_factory=list)
    citations: list[PolicyCitation] = Field(default_factory=list)
    missing_evidence: list[str] = Field(default_factory=list)
    rationale: str = Field(default="", max_length=MAX_TEXT_LENGTH)


class ReviewDecision(BaseModel):
    """The human-gate record produced by POST /cases/{id}/review."""

    analyst_id: str
    decision: ReviewOutcome
    rationale: str = Field(min_length=1, max_length=MAX_TEXT_LENGTH)
    timestamp: datetime
    audit_event_ids: list[str] = Field(default_factory=list)
    final_route: Optional[RecommendedRoute] = None


class AuditEvent(BaseModel):
    """Append-only, hash-chained audit record."""

    event_id: str
    case_id: Optional[str] = Field(default=None, pattern=CASE_ID_PATTERN)
    actor: str
    action: str
    timestamp: datetime
    prev_hash: str
    event_hash: str
    payload: dict[str, Any] = Field(default_factory=dict)


class Case(BaseModel):
    case_id: str = Field(pattern=CASE_ID_PATTERN)
    customer_id: str = Field(pattern=CUSTOMER_ID_PATTERN)
    transaction_id: str = Field(pattern=TRANSACTION_ID_PATTERN)
    status: CaseStatus = CaseStatus.INTAKE
    complaint: Optional[Complaint] = None
    created_at: datetime
    updated_at: Optional[datetime] = None

    @field_validator("complaint")
    @classmethod
    def complaint_ids_match(cls, v: Optional[Complaint], info):
        if v is not None:
            data = info.data
            for field_name in ("case_id", "customer_id", "transaction_id"):
                if getattr(v, field_name) != data.get(field_name):
                    raise ValueError(f"complaint {field_name} does not match case")
        return v
