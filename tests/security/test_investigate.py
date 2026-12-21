"""POST /cases/{id}/investigate -- runtime selection, state transitions."""

import pytest
from fastapi.testclient import TestClient

from app.core.db import get_session_factory
from app.core.gate import mark_pending_human_review
from app.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def _token(client, username, password):
    resp = client.post("/auth/login", json={"username": username, "password": password})
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def _fresh_case(client) -> str:
    headers = _token(client, "customer1", "Cust1-Pass!")
    resp = client.post(
        "/cases",
        headers=headers,
        json={
            "customer_id": "CUST-1024",
            "transaction_id": "TXN-98765",
            "allegation_category": "unauthorized",
            "text": "I did not make this INR 45,000 payment. I was in Bengaluru.",
            "customer_reported_location": "Bengaluru",
        },
    )
    assert resp.status_code == 201
    return resp.json()["case_id"]


@pytest.mark.parametrize("runtime", ["langgraph", "adk"])
def test_analyst_can_investigate_with_both_runtimes(client, runtime):
    case_id = _fresh_case(client)
    resp = client.post(
        f"/cases/{case_id}/investigate",
        params={"runtime": runtime},
        headers=_token(client, "analyst1", "Analyst1-Pass!"),
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["status"] == "pending_human_review"
    assert body["recommendation"]["human_review_required"] is True
    assert body["recommendation"]["recommended_route"] == "priority_review"
    assert body["recommendation"]["citations"][0]["chunk_id"] == "POL-UAT-004"


def test_investigate_moves_case_to_pending(client):
    case_id = _fresh_case(client)
    headers = _token(client, "analyst1", "Analyst1-Pass!")
    client.post(f"/cases/{case_id}/investigate", params={"runtime": "langgraph"}, headers=headers)
    resp = client.get(f"/cases/{case_id}", headers=headers)
    assert resp.json()["status"] == "pending_human_review"


def test_invalid_runtime_422(client):
    case_id = _fresh_case(client)
    resp = client.post(
        f"/cases/{case_id}/investigate",
        params={"runtime": "skynet"},
        headers=_token(client, "analyst1", "Analyst1-Pass!"),
    )
    assert resp.status_code == 422


def test_customer_cannot_investigate(client):
    case_id = _fresh_case(client)
    resp = client.post(
        f"/cases/{case_id}/investigate",
        params={"runtime": "langgraph"},
        headers=_token(client, "customer1", "Cust1-Pass!"),
    )
    assert resp.status_code == 403


def test_unauthenticated_investigate_401(client):
    assert client.post("/cases/BFS-FRD-1001/investigate", params={"runtime": "adk"}).status_code == 401


def test_investigate_missing_case_404(client):
    resp = client.post(
        "/cases/BFS-FRD-9999/investigate",
        params={"runtime": "langgraph"},
        headers=_token(client, "analyst1", "Analyst1-Pass!"),
    )
    assert resp.status_code == 404


def test_investigate_closed_case_409(client):
    case_id = _fresh_case(client)
    session = get_session_factory()()
    mark_pending_human_review(session, case_id, actor="test-setup")
    session.commit()
    session.close()
    headers = _token(client, "analyst1", "Analyst1-Pass!")
    client.post(
        f"/cases/{case_id}/review",
        headers=headers,
        json={"decision": "approved", "rationale": "done"},
    )
    resp = client.post(
        f"/cases/{case_id}/investigate",
        params={"runtime": "langgraph"},
        headers=headers,
    )
    assert resp.status_code == 409


def test_investigation_writes_audit_events(client):
    case_id = _fresh_case(client)
    headers = _token(client, "analyst1", "Analyst1-Pass!")
    client.post(f"/cases/{case_id}/investigate", params={"runtime": "adk"}, headers=headers)
    resp = client.get(f"/cases/{case_id}/audit", headers=headers)
    actions = {e["action"] for e in resp.json()["events"]}
    assert {"intake_completed", "evidence_gathered", "risk_assessed",
            "policy_retrieved", "recommendation_generated",
            "pending_human_review", "investigation_completed"} <= actions
