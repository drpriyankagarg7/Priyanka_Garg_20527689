"""Audit chain: append-only, hash-linked, tamper-evident.

Runs on its own throwaway SQLite engine so the tamper test cannot poison
the shared application test database.
"""

import inspect
import json

import pytest
from sqlalchemy import create_engine, update
from sqlalchemy.orm import sessionmaker

from app.core import audit
from app.core.db import AuditEventRow, Base


@pytest.fixture()
def session(tmp_path):
    engine = create_engine(
        f"sqlite:///{tmp_path}/audit.db", connect_args={"check_same_thread": False}
    )
    Base.metadata.create_all(engine)
    s = sessionmaker(bind=engine)()
    try:
        yield s
    finally:
        s.close()


def test_events_chain_and_verify(session):
    e1 = audit.write_event(
        session, actor="tester", action="t1", case_id="BFS-FRD-1001"
    )
    e2 = audit.write_event(
        session, actor="tester", action="t2", case_id="BFS-FRD-1001"
    )
    session.commit()
    assert e2.prev_hash == e1.event_hash
    assert audit.verify_chain(session) is True


def test_tampering_breaks_chain(session):
    target = audit.write_event(
        session, actor="tester", action="tamper_me", case_id="BFS-FRD-1001"
    )
    session.commit()
    # Simulate a storage-level tamper: rewrite the payload directly,
    # bypassing the audit module entirely.
    session.execute(
        update(AuditEventRow)
        .where(AuditEventRow.event_id == target.event_id)
        .values(payload_json=json.dumps({"forged": True}))
    )
    session.commit()
    assert audit.verify_chain(session) is False


def test_audit_module_has_no_update_or_delete():
    public = [
        name
        for name, _ in inspect.getmembers(audit, inspect.isfunction)
        if not name.startswith("_")
    ]
    assert not any(
        "update" in name or "delete" in name or "remove" in name
        for name in public
    ), public


def test_genesis_event_uses_genesis_prev_hash(session):
    audit.write_event(session, actor="tester", action="t1")
    session.commit()
    first = session.query(AuditEventRow).order_by(AuditEventRow.seq).first()
    assert first.prev_hash == audit.GENESIS_HASH
