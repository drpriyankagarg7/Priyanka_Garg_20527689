"""Append-only, hash-chained audit log.

Hard rule (AGENTS.md section 2): this module exposes no update or delete.
Events are linked by sha256 over the previous hash plus the canonical
event content, so verify_chain() detects any tampering or reordering.
"""

from __future__ import annotations

import hashlib
import json
import uuid
from datetime import datetime, timezone
from typing import Any, Optional

from sqlalchemy.orm import Session

from app.core.db import AuditEventRow

GENESIS_HASH = "0" * 64


def _canonical_timestamp(timestamp: datetime) -> str:
    if timestamp.tzinfo is not None:
        timestamp = timestamp.astimezone(timezone.utc).replace(tzinfo=None)
    return timestamp.isoformat()


def _canonical(
    event_id: str,
    case_id: Optional[str],
    actor: str,
    action: str,
    timestamp: datetime,
    payload: dict[str, Any],
) -> str:
    return json.dumps(
        {
            "event_id": event_id,
            "case_id": case_id,
            "actor": actor,
            "action": action,
            "timestamp": _canonical_timestamp(timestamp),
            "payload": payload,
        },
        sort_keys=True,
        default=str,
    )


def _hash(prev_hash: str, canonical: str) -> str:
    return hashlib.sha256((prev_hash + canonical).encode("utf-8")).hexdigest()


def write_event(
    session: Session,
    *,
    actor: str,
    action: str,
    case_id: Optional[str] = None,
    payload: Optional[dict[str, Any]] = None,
) -> AuditEventRow:
    last = session.query(AuditEventRow).order_by(AuditEventRow.seq.desc()).first()
    prev_hash = last.event_hash if last else GENESIS_HASH
    event_id = f"EVT-{uuid.uuid4().hex[:12]}"
    timestamp = datetime.now(timezone.utc)
    body = payload or {}
    canonical = _canonical(event_id, case_id, actor, action, timestamp, body)
    row = AuditEventRow(
        event_id=event_id,
        case_id=case_id,
        actor=actor,
        action=action,
        timestamp=timestamp,
        prev_hash=prev_hash,
        event_hash=_hash(prev_hash, canonical),
        payload_json=json.dumps(body, default=str),
    )
    session.add(row)
    session.flush()
    return row


def list_events(session: Session, case_id: Optional[str] = None) -> list[AuditEventRow]:
    query = session.query(AuditEventRow).order_by(AuditEventRow.seq)
    if case_id is not None:
        query = query.filter(AuditEventRow.case_id == case_id)
    return query.all()


def verify_chain(session: Session) -> bool:
    prev_hash = GENESIS_HASH
    for row in session.query(AuditEventRow).order_by(AuditEventRow.seq):
        canonical = _canonical(
            row.event_id,
            row.case_id,
            row.actor,
            row.action,
            row.timestamp,
            json.loads(row.payload_json),
        )
        if row.prev_hash != prev_hash or row.event_hash != _hash(prev_hash, canonical):
            return False
        prev_hash = row.event_hash
    return True


def row_to_dict(row: AuditEventRow) -> dict[str, Any]:
    return {
        "event_id": row.event_id,
        "case_id": row.case_id,
        "actor": row.actor,
        "action": row.action,
        "timestamp": row.timestamp.isoformat(),
        "prev_hash": row.prev_hash,
        "event_hash": row.event_hash,
        "payload": json.loads(row.payload_json),
    }
