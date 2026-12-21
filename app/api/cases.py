"""Case endpoints: create (customer), view (owner/analyst), analyst queue,
analyst audit trail.

The finalize path (POST /cases/{id}/review) is intentionally absent here;
it is delivered by the human-gate phase and is the only route to a final
status.
"""

from __future__ import annotations

import json
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core import audit
from app.core.db import (
    CaseRow,
    UserRow,
    case_to_json,
    get_db,
    next_case_id,
    utcnow,
)
from app.core.models import (
    MAX_TEXT_LENGTH,
    AllegationCategory,
    Case,
    CaseStatus,
    Complaint,
    CUSTOMER_ID_PATTERN,
    TRANSACTION_ID_PATTERN,
)
from app.core.gate import mark_pending_human_review
from app.core.security import ROLE_ANALYST, ROLE_CUSTOMER
from app.runtimes import RUNTIMES, get_runtime
from app.runtimes.base import InvestigationResult
from app.api.deps import get_current_user, require_role

router = APIRouter(prefix="/cases", tags=["cases"])


class CaseCreateRequest(BaseModel):
    customer_id: str = Field(pattern=CUSTOMER_ID_PATTERN)
    transaction_id: str = Field(pattern=TRANSACTION_ID_PATTERN)
    allegation_category: AllegationCategory
    text: str = Field(min_length=1, max_length=MAX_TEXT_LENGTH)
    customer_reported_location: Optional[str] = Field(default=None, max_length=128)


class CaseOut(BaseModel):
    case_id: str
    customer_id: str
    transaction_id: str
    status: str
    created_at: str


def _to_out(row: CaseRow) -> CaseOut:
    return CaseOut(
        case_id=row.case_id,
        customer_id=row.customer_id,
        transaction_id=row.transaction_id,
        status=row.status,
        created_at=row.created_at.isoformat(),
    )


@router.post("", response_model=CaseOut, status_code=status.HTTP_201_CREATED)
def create_case(
    body: CaseCreateRequest,
    session: Session = Depends(get_db),
    user: UserRow = Depends(require_role(ROLE_CUSTOMER)),
) -> CaseOut:
    if body.customer_id != user.customer_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="customers may only submit cases for their own customer_id",
        )
    case_id = next_case_id(session)
    complaint = {
        "complaint_id": f"CMP-{case_id.rsplit('-', 1)[1]}",
        "case_id": case_id,
        "customer_id": body.customer_id,
        "transaction_id": body.transaction_id,
        "allegation_category": body.allegation_category.value,
        "text": body.text,
        "customer_reported_location": body.customer_reported_location,
        "submitted_at": utcnow().isoformat(),
    }
    row = CaseRow(
        case_id=case_id,
        customer_id=body.customer_id,
        transaction_id=body.transaction_id,
        status=CaseStatus.INTAKE.value,
        complaint_json=case_to_json(complaint),
        created_at=utcnow(),
    )
    session.add(row)
    audit.write_event(
        session,
        actor=user.username,
        action="case_created",
        case_id=case_id,
        payload={"customer_id": body.customer_id, "transaction_id": body.transaction_id},
    )
    session.commit()
    return _to_out(row)


def _get_visible_case(session: Session, case_id: str, user: UserRow) -> CaseRow:
    row = session.get(CaseRow, case_id)
    if row is None or (
        user.role == ROLE_CUSTOMER and row.customer_id != user.customer_id
    ):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="case not found")
    return row


@router.get("", response_model=list[CaseOut])
def review_queue(
    session: Session = Depends(get_db),
    user: UserRow = Depends(require_role(ROLE_ANALYST)),
) -> list[CaseOut]:
    rows = session.query(CaseRow).order_by(CaseRow.created_at).all()
    audit.write_event(session, actor=user.username, action="review_queue_viewed")
    session.commit()
    return [_to_out(r) for r in rows]


@router.get("/{case_id}", response_model=CaseOut)
def get_case(
    case_id: str,
    session: Session = Depends(get_db),
    user: UserRow = Depends(get_current_user),
) -> CaseOut:
    row = _get_visible_case(session, case_id, user)
    audit.write_event(
        session, actor=user.username, action="case_viewed", case_id=case_id
    )
    session.commit()
    return _to_out(row)


@router.post("/{case_id}/investigate", response_model=InvestigationResult)
def investigate(
    case_id: str,
    runtime: str,
    session: Session = Depends(get_db),
    user: UserRow = Depends(require_role(ROLE_ANALYST)),
) -> InvestigationResult:
    if runtime not in RUNTIMES:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"runtime must be one of {RUNTIMES}",
        )
    row = session.get(CaseRow, case_id)
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="case not found")
    if row.status not in (CaseStatus.INTAKE.value, CaseStatus.INVESTIGATING.value):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"case is {row.status}; cannot investigate",
        )

    complaint = Complaint.model_validate(json.loads(row.complaint_json))
    rt = get_runtime(runtime, session=session)
    result = rt.investigate(
        Case(
            case_id=row.case_id,
            customer_id=row.customer_id,
            transaction_id=row.transaction_id,
            status=CaseStatus(row.status),
            created_at=row.created_at,
        ),
        complaint,
    )
    row.status = CaseStatus.INVESTIGATING.value
    mark_pending_human_review(session, case_id, actor=user.username)
    row.result_json = json.dumps(result.model_dump(mode="json"), default=str)
    audit.write_event(
        session,
        actor=user.username,
        action="investigation_completed",
        case_id=case_id,
        payload={"runtime": runtime},
    )
    session.commit()
    return result


@router.get("/{case_id}/audit")
def get_case_audit(
    case_id: str,
    session: Session = Depends(get_db),
    user: UserRow = Depends(require_role(ROLE_ANALYST)),
) -> dict:
    if session.get(CaseRow, case_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="case not found")
    events = [audit.row_to_dict(r) for r in audit.list_events(session, case_id)]
    audit.write_event(
        session, actor=user.username, action="audit_viewed", case_id=case_id
    )
    session.commit()
    return {"case_id": case_id, "events": events, "chain_valid": audit.verify_chain(session)}
