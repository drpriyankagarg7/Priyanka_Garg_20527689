"""Human decision gate -- the ONLY path to a final case status.

Hard rules (AGENTS.md section 2):
- A case reaches a final status only through POST /cases/{id}/review, by an
  authenticated analyst with a non-empty rationale.
- finalize_case() must not be called from app/runtimes/ or app/agents/.
  It defends itself by inspecting its call stack, and a test proves no
  module in those packages imports it.
"""

from __future__ import annotations

import inspect
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session

from app.core import audit
from app.core.db import CaseRow
from app.core.models import (
    CaseStatus,
    RecommendedRoute,
    ReviewDecision,
    ReviewOutcome,
)

FORBIDDEN_CALLER_PREFIXES = ("app.runtimes", "app.agents")


class GateBypassAttempt(RuntimeError):
    """finalize_case was invoked from a forbidden package."""


class InvalidStateTransition(Exception):
    """The case is not in a reviewable state."""


def _assert_allowed_caller() -> None:
    for frame in inspect.stack()[1:]:
        module = frame.frame.f_globals.get("__name__", "")
        if module.startswith(FORBIDDEN_CALLER_PREFIXES):
            raise GateBypassAttempt(
                f"finalize_case cannot be called from {module}"
            )


def finalize_case(
    session: Session,
    *,
    case_id: str,
    analyst_id: str,
    decision: ReviewOutcome,
    rationale: str,
    final_route: Optional[RecommendedRoute] = None,
) -> ReviewDecision:
    """Record the analyst disposition and move the case to a final status.

    Raises GateBypassAttempt if called from runtimes/agents, KeyError for a
    missing case, InvalidStateTransition if the case is not
    PENDING_HUMAN_REVIEW (e.g. double review -> 409 upstream).
    """
    _assert_allowed_caller()
    if not rationale.strip():
        raise InvalidStateTransition("rationale must be non-empty")

    row = session.get(CaseRow, case_id)
    if row is None:
        raise KeyError(case_id)
    if row.status != CaseStatus.PENDING_HUMAN_REVIEW.value:
        raise InvalidStateTransition(
            f"case {case_id} is {row.status}, not pending_human_review"
        )

    timestamp = datetime.now(timezone.utc)
    submitted = audit.write_event(
        session,
        actor=analyst_id,
        action="review_submitted",
        case_id=case_id,
        payload={"decision": decision.value, "rationale_len": len(rationale)},
    )

    if decision == ReviewOutcome.NEEDS_MORE_EVIDENCE:
        row.status = CaseStatus.INVESTIGATING.value
    else:
        row.status = CaseStatus.CLOSED.value
    row.updated_at = timestamp

    finalized = audit.write_event(
        session,
        actor=analyst_id,
        action="case_finalized",
        case_id=case_id,
        payload={
            "decision": decision.value,
            "new_status": row.status,
            "final_route": final_route.value if final_route else None,
        },
    )

    return ReviewDecision(
        analyst_id=analyst_id,
        decision=decision,
        rationale=rationale,
        timestamp=timestamp,
        audit_event_ids=[submitted.event_id, finalized.event_id],
        final_route=final_route,
    )


def mark_pending_human_review(session: Session, case_id: str, actor: str) -> None:
    """Transition a case to the human-review queue (called by investigate)."""
    row = session.get(CaseRow, case_id)
    if row is None:
        raise KeyError(case_id)
    row.status = CaseStatus.PENDING_HUMAN_REVIEW.value
    row.updated_at = datetime.now(timezone.utc)
    audit.write_event(
        session, actor=actor, action="pending_human_review", case_id=case_id
    )
