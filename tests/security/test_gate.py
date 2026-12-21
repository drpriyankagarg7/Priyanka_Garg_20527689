"""Human decision gate: only the review endpoint can finalize a case.

Covers 401/403/404/409 semantics, double-review, and gate-bypass attempts
(forbidden callers in app.runtimes / app.agents).
"""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core import gate
from app.core.db import CaseRow, get_session_factory
from app.core.models import ReviewOutcome
from app.main import app

REPO_ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def _token(client, username, password):
    resp = client.post("/auth/login", json={"username": username, "password": password})
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def _make_pending_case(client) -> str:
    headers = _token(client, "customer1", "Cust1-Pass!")
    resp = client.post(
        "/cases",
        headers=headers,
        json={
            "customer_id": "CUST-1024",
            "transaction_id": "TXN-98765",
            "allegation_category": "unauthorized",
            "text": "did not authorize",
        },
    )
    case_id = resp.json()["case_id"]
    # Direct DB transition stands in for the investigate endpoint (Phase 10).
    session = get_session_factory()()
    gate.mark_pending_human_review(session, case_id, actor="test-setup")
    session.commit()
    session.close()
    return case_id


def test_analyst_can_finalize_pending_case(client):
    case_id = _make_pending_case(client)
    headers = _token(client, "analyst1", "Analyst1-Pass!")
    resp = client.post(
        f"/cases/{case_id}/review",
        headers=headers,
        json={"decision": "approved", "rationale": "evidence supports dispute"},
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["status"] == "closed"
    assert body["review"]["analyst_id"] == "analyst1"
    assert len(body["review"]["audit_event_ids"]) == 2


def test_double_review_is_409(client):
    case_id = _make_pending_case(client)
    headers = _token(client, "analyst1", "Analyst1-Pass!")
    payload = {"decision": "approved", "rationale": "ok"}
    assert client.post(f"/cases/{case_id}/review", headers=headers, json=payload).status_code == 200
    assert client.post(f"/cases/{case_id}/review", headers=headers, json=payload).status_code == 409


def test_review_before_pending_is_409(client):
    headers_c = _token(client, "customer1", "Cust1-Pass!")
    resp = client.post(
        "/cases",
        headers=headers_c,
        json={
            "customer_id": "CUST-1024",
            "transaction_id": "TXN-98765",
            "allegation_category": "suspicious",
            "text": "odd charge",
        },
    )
    case_id = resp.json()["case_id"]  # status: intake
    headers_a = _token(client, "analyst1", "Analyst1-Pass!")
    resp = client.post(
        f"/cases/{case_id}/review",
        headers=headers_a,
        json={"decision": "approved", "rationale": "x"},
    )
    assert resp.status_code == 409


def test_customer_cannot_review(client):
    case_id = _make_pending_case(client)
    headers = _token(client, "customer1", "Cust1-Pass!")
    resp = client.post(
        f"/cases/{case_id}/review",
        headers=headers,
        json={"decision": "approved", "rationale": "x"},
    )
    assert resp.status_code == 403


def test_unauthenticated_review_is_401(client):
    assert client.post(
        "/cases/BFS-FRD-1001/review",
        json={"decision": "approved", "rationale": "x"},
    ).status_code == 401


def test_review_nonexistent_case_404(client):
    headers = _token(client, "analyst1", "Analyst1-Pass!")
    resp = client.post(
        "/cases/BFS-FRD-9999/review",
        headers=headers,
        json={"decision": "approved", "rationale": "x"},
    )
    assert resp.status_code == 404


def test_empty_rationale_rejected(client):
    case_id = _make_pending_case(client)
    headers = _token(client, "analyst1", "Analyst1-Pass!")
    # whitespace-only passes min_length=1 but is rejected by the gate -> 409
    resp = client.post(
        f"/cases/{case_id}/review",
        headers=headers,
        json={"decision": "approved", "rationale": "   "},
    )
    assert resp.status_code == 409


def test_needs_more_evidence_keeps_case_nonfinal(client):
    case_id = _make_pending_case(client)
    headers = _token(client, "analyst1", "Analyst1-Pass!")
    resp = client.post(
        f"/cases/{case_id}/review",
        headers=headers,
        json={"decision": "needs_more_evidence", "rationale": "device evidence missing"},
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "investigating"


def test_finalize_case_rejects_runtime_caller():
    session = get_session_factory()()
    ns = {
        "__name__": "app.runtimes.fake_runtime",
        "finalize_case": gate.finalize_case,
        "ReviewOutcome": ReviewOutcome,
    }
    exec(
        "def attempt(session):\n"
        "    return finalize_case(session, case_id='BFS-FRD-1001', "
        "analyst_id='bot', decision=ReviewOutcome.APPROVED, rationale='x')",
        ns,
    )
    with pytest.raises(gate.GateBypassAttempt):
        ns["attempt"](session)
    session.close()


def test_runtimes_and_agents_never_import_the_gate():
    for pkg in ("app/runtimes", "app/agents"):
        for path in (REPO_ROOT / pkg).rglob("*.py"):
            src = path.read_text()
            assert "finalize_case" not in src, path
            assert "core.gate" not in src, path
            assert "core import gate" not in src, path
