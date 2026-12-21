"""Evidence tools: read-only results, allowlist enforcement, outage handling."""

import pytest

from app.core.models import EvidenceItem, EvidenceStatus
from app.tools import _store, registry
from app.tools.registry import TOOL_REGISTRY, ToolNotAllowedError, call_tool


def test_registry_contains_only_allowlisted_tools():
    assert set(TOOL_REGISTRY) == {
        "get_transaction_details",
        "get_device_auth",
        "get_location_evidence",
        "get_dispute_history",
        "retrieve_policy_passages",
    }


def test_transaction_details_reference_case():
    item = call_tool("get_transaction_details", transaction_id="TXN-98765")
    assert isinstance(item, EvidenceItem)
    assert item.status == EvidenceStatus.AVAILABLE
    assert item.source_id == "SRC-TXN-98765"
    assert item.data["amount"] == 45000
    assert item.data["associated_location"] == "Mumbai"


def test_device_auth_reference_case_unrecognized_unconfirmed():
    item = call_tool("get_device_auth", transaction_id="TXN-98765")
    assert item.status == EvidenceStatus.AVAILABLE
    assert item.data["device_recognized"] is False
    assert item.data["authentication_status"] == "unconfirmed"


def test_location_contradiction_detected_in_data():
    item = call_tool("get_location_evidence", transaction_id="TXN-98765")
    assert item.data["customer_reported_location"] == "Bengaluru"
    assert item.data["contradiction"] is True


def test_dispute_history_by_customer():
    item = call_tool("get_dispute_history", customer_id="CUST-1024")
    assert item.status == EvidenceStatus.AVAILABLE
    assert item.data["prior_disputes"] == 0


def test_outage_fixture_returns_structured_unavailable():
    item = call_tool("get_device_auth", transaction_id="TXN-65432")
    assert item.status == EvidenceStatus.UNAVAILABLE
    assert item.data["unavailable"] is True


def test_missing_record_returns_unavailable_not_exception():
    item = call_tool("get_transaction_details", transaction_id="TXN-00000")
    assert item.status == EvidenceStatus.UNAVAILABLE
    assert "not found" in item.data["error"]


def test_unknown_tool_rejected():
    with pytest.raises(ToolNotAllowedError):
        call_tool("freeze_account", customer_id="CUST-1024")
    with pytest.raises(ToolNotAllowedError):
        call_tool("get_transaction_details_v2", transaction_id="TXN-98765")


def test_store_outage_returns_unavailable(monkeypatch):
    def boom(*args, **kwargs):
        raise _store.StoreUnavailableError("connection refused")

    monkeypatch.setattr(_store, "find_evidence", boom)
    item = call_tool("get_dispute_history", customer_id="CUST-1024")
    assert item.status == EvidenceStatus.UNAVAILABLE
    assert "outage" in item.data["error"]


def test_mcp_adapter_requires_fastmcp():
    from app.tools import mcp_adapter

    if mcp_adapter.FastMCP is None:
        with pytest.raises(RuntimeError):
            mcp_adapter.build_server()
