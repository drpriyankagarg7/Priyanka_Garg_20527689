"""Shared investigation pipeline (framework-agnostic).

Runs intake -> evidence -> risk -> policy -> reporting in plain Python.
Runtimes orchestrate these steps with their own constructs but must
return the same InvestigationResult. Optionally writes audit events
when a DB session is supplied.
"""

from __future__ import annotations

from typing import Optional

from sqlalchemy.orm import Session

from app.agents import evidence_agent, intake_agent, policy_agent, reporting, risk_agent
from app.core import audit
from app.core.models import Case, Complaint
from app.runtimes.base import InvestigationResult


def run_investigation(
    case: Case,
    complaint: Complaint,
    session: Optional[Session] = None,
    actor: str = "system",
) -> InvestigationResult:
    def _audit(action: str, payload: dict | None = None) -> None:
        if session is not None:
            audit.write_event(
                session, actor=actor, action=action, case_id=case.case_id, payload=payload
            )

    facts = intake_agent.run(complaint)
    _audit("intake_completed", {"flags": facts.validation_flags})

    evidence = evidence_agent.run(case, complaint)
    _audit("evidence_gathered", {"source_ids": evidence.source_ids()})

    risk = risk_agent.run(complaint, evidence)
    _audit(
        "risk_assessed",
        {"indicators": risk.observed_indicators, "contradictions": risk.contradictions},
    )

    policy = policy_agent.run(complaint, evidence, facts.summary)
    _audit(
        "policy_retrieved" if policy.status == "ok" else "policy_abstained",
        {"missing": policy.missing, "flags": policy.flags},
    )

    recommendation = reporting.build_recommendation(evidence, risk, policy)
    _audit(
        "recommendation_generated",
        {
            "priority": recommendation.review_priority.value,
            "route": recommendation.recommended_route.value,
        },
    )
    if session is not None:
        session.commit()

    return InvestigationResult(
        case_id=case.case_id,
        facts=facts,
        evidence=evidence,
        risk=risk,
        policy=policy,
        recommendation=recommendation,
        missing_evidence=recommendation.missing_evidence,
    )
