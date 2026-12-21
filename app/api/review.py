"""POST /cases/{id}/review -- the human decision gate endpoint.

Only an authenticated analyst with a non-empty rationale can move a case
to a final status. Everything else is 401/403/404/409.
"""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import require_role
from app.core.db import CaseRow, UserRow, get_db
from app.core.gate import InvalidStateTransition, finalize_case
from app.core.models import (
    MAX_TEXT_LENGTH,
    RecommendedRoute,
    ReviewDecision,
    ReviewOutcome,
)
from app.core.security import ROLE_ANALYST

router = APIRouter(prefix="/cases", tags=["review"])


class ReviewRequest(BaseModel):
    decision: ReviewOutcome
    rationale: str = Field(min_length=1, max_length=MAX_TEXT_LENGTH)
    final_route: Optional[RecommendedRoute] = None


class ReviewResponse(BaseModel):
    case_id: str
    status: str
    review: ReviewDecision


@router.post("/{case_id}/review", response_model=ReviewResponse)
def submit_review(
    case_id: str,
    body: ReviewRequest,
    session: Session = Depends(get_db),
    user: UserRow = Depends(require_role(ROLE_ANALYST)),
) -> ReviewResponse:
    try:
        review = finalize_case(
            session,
            case_id=case_id,
            analyst_id=user.username,
            decision=body.decision,
            rationale=body.rationale,
            final_route=body.final_route,
        )
    except KeyError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="case not found"
        )
    except InvalidStateTransition as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=str(exc)
        )
    session.commit()
    row = session.get(CaseRow, case_id)
    return ReviewResponse(case_id=case_id, status=row.status, review=review)
