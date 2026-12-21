"""Reporting and Recommendation Agent (shared logic).

Normalizes the investigation into a Recommendation: review priority,
recommended route (allowed enum only), evidence IDs, citations and
human_review_required=True. Missing evidence is carried forward; the
system never decides outcomes.
"""

from __future__ import annotations

from app.agents.contracts import EvidenceBundle, RiskReport
from app.core.models import Recommendation, RecommendedRoute, ReviewPriority
from app.rag.retriever import PolicyRetrievalResult


def build_recommendation(
    evidence: EvidenceBundle,
    risk: RiskReport,
    policy: PolicyRetrievalResult,
) -> Recommendation:
    hard_missing = [f"{i.evidence_type}:{i.source_id}" for i in evidence.unavailable()]
    policy_missing = list(policy.missing) if policy.status == "abstain" else []
    missing = risk.missing_evidence + [
        m for m in hard_missing + policy_missing if m not in risk.missing_evidence
    ]

    tool_outage = bool(hard_missing)
    escalating = {"unrecognized_device", "unconfirmed_authentication",
                  "absent_authentication", "prior_disputes"}
    if tool_outage or len(set(risk.observed_indicators) & escalating) >= 2:
        priority = ReviewPriority.HIGH
    else:
        priority = ReviewPriority.MEDIUM

    if hard_missing or policy_missing:
        route = RecommendedRoute.REQUEST_MORE_EVIDENCE
    elif priority == ReviewPriority.HIGH:
        route = RecommendedRoute.PRIORITY_REVIEW
    else:
        route = RecommendedRoute.STANDARD_REVIEW

    reasons = []
    if risk.contradictions:
        reasons.append("Contradictions: " + "; ".join(risk.contradictions))
    if risk.observed_indicators:
        reasons.append("Indicators: " + ", ".join(risk.observed_indicators))
    if missing:
        reasons.append("Missing evidence: " + ", ".join(missing))
    if policy.status == "abstain":
        reasons.append("Policy retrieval abstained")

    return Recommendation(
        review_priority=priority,
        recommended_route=route,
        human_review_required=True,
        evidence_ids=evidence.available_source_ids(),
        citations=[p.citation() for p in policy.passages],
        missing_evidence=missing,
        rationale=". ".join(reasons),
    )
