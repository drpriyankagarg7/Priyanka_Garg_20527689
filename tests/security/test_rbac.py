"""RBAC, ownership and input-validation enforcement.

401 unauthenticated / 403 wrong role / 404 cases the caller may not see /
422 invalid payloads (AGENTS.md section 6).
"""

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def _token(client, username: str, password: str) -> dict:
    resp = client.post("/auth/login", json={"username": username, "password": password})
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


@pytest.fixture(scope="module")
def customer1_headers(client):
    return _token(client, "customer1", "Cust1-Pass!")


@pytest.fixture(scope="module")
def customer2_headers(client):
    return _token(client, "customer2", "Cust2-Pass!")


@pytest.fixture(scope="module")
def analyst_headers(client):
    return _token(client, "analyst1", "Analyst1-Pass!")


@pytest.fixture(scope="module")
def customer1_case(client, customer1_headers):
    resp = client.post(
        "/cases",
        headers=customer1_headers,
        json={
            "customer_id": "CUST-1024",
            "transaction_id": "TXN-98765",
            "allegation_category": "unauthorized",
            "text": "I did not authorize this payment.",
            "customer_reported_location": "Bengaluru",
        },
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def test_customer_can_create_own_case(customer1_case):
    assert customer1_case["case_id"].startswith("BFS-FRD-")
    assert customer1_case["status"] == "intake"


def test_customer_cannot_create_for_other_customer(client, customer1_headers):
    resp = client.post(
        "/cases",
        headers=customer1_headers,
        json={
            "customer_id": "CUST-2048",
            "transaction_id": "TXN-11111",
            "allegation_category": "duplicate",
            "text": "charged twice",
        },
    )
    assert resp.status_code == 403


def test_analyst_cannot_create_case(client, analyst_headers):
    resp = client.post(
        "/cases",
        headers=analyst_headers,
        json={
            "customer_id": "CUST-1024",
            "transaction_id": "TXN-11111",
            "allegation_category": "duplicate",
            "text": "charged twice",
        },
    )
    assert resp.status_code == 403


def test_customer_cannot_list_review_queue(client, customer1_headers):
    assert client.get("/cases", headers=customer1_headers).status_code == 403


def test_analyst_can_list_review_queue(client, analyst_headers):
    resp = client.get("/cases", headers=analyst_headers)
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


def test_owner_can_view_case(client, customer1_headers, customer1_case):
    resp = client.get(
        f"/cases/{customer1_case['case_id']}", headers=customer1_headers
    )
    assert resp.status_code == 200


def test_other_customer_gets_404_not_403(client, customer2_headers, customer1_case):
    resp = client.get(
        f"/cases/{customer1_case['case_id']}", headers=customer2_headers
    )
    assert resp.status_code == 404


def test_analyst_can_view_any_case(client, analyst_headers, customer1_case):
    resp = client.get(
        f"/cases/{customer1_case['case_id']}", headers=analyst_headers
    )
    assert resp.status_code == 200


def test_customer_cannot_view_audit(client, customer1_headers, customer1_case):
    resp = client.get(
        f"/cases/{customer1_case['case_id']}/audit", headers=customer1_headers
    )
    assert resp.status_code == 403


def test_analyst_can_view_audit(client, analyst_headers, customer1_case):
    resp = client.get(
        f"/cases/{customer1_case['case_id']}/audit", headers=analyst_headers
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["chain_valid"] is True
    actions = {e["action"] for e in body["events"]}
    assert "case_created" in actions


def test_missing_case_404(client, analyst_headers):
    assert client.get("/cases/BFS-FRD-9999", headers=analyst_headers).status_code == 404


@pytest.mark.parametrize(
    "payload",
    [
        {"customer_id": "BAD", "transaction_id": "TXN-98765",
         "allegation_category": "unauthorized", "text": "x"},
        {"customer_id": "CUST-1024", "transaction_id": "T-1",
         "allegation_category": "unauthorized", "text": "x"},
        {"customer_id": "CUST-1024", "transaction_id": "TXN-98765",
         "allegation_category": "refund-me", "text": "x"},
        {"customer_id": "CUST-1024", "transaction_id": "TXN-98765",
         "allegation_category": "unauthorized", "text": "y" * 5001},
    ],
)
def test_invalid_payloads_422(client, customer1_headers, payload):
    resp = client.post("/cases", headers=customer1_headers, json=payload)
    assert resp.status_code == 422
