"""Authentication behavior: 401 for bad/missing credentials."""

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def test_health_is_open(client):
    assert client.get("/health").status_code == 200


def test_login_success_returns_token(client):
    resp = client.post(
        "/auth/login", json={"username": "analyst1", "password": "Analyst1-Pass!"}
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]


def test_login_wrong_password_401(client):
    resp = client.post(
        "/auth/login", json={"username": "analyst1", "password": "wrong"}
    )
    assert resp.status_code == 401


def test_login_unknown_user_401(client):
    resp = client.post(
        "/auth/login", json={"username": "nosuchuser", "password": "x"}
    )
    assert resp.status_code == 401


def test_protected_endpoint_without_token_401(client):
    assert client.get("/cases/BFS-FRD-1001").status_code == 401


def test_garbage_token_401(client):
    resp = client.get(
        "/cases/BFS-FRD-1001", headers={"Authorization": "Bearer not-a-jwt"}
    )
    assert resp.status_code == 401


def test_malformed_auth_header_401(client):
    resp = client.get("/cases", headers={"Authorization": "Token abc"})
    assert resp.status_code == 401
