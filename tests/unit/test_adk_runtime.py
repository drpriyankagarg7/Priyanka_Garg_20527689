"""ADK runtime: coordinator+specialists, FunctionTool allowlist, approval gate."""

import json
from pathlib import Path

import pytest

from app.core.models import Case, Complaint, RecommendedRoute
from app.runtimes.adk_runtime import AdkRuntime, HumanApprovalGate
from app.runtimes.base import InvestigationResult, InvestigationRuntime

FIXTURES = json.loads(
    (Path(__file__).resolve().parents[2] / "data" / "fixtures.json").read_text()
)["cases"]


@pytest.fixture()
def runtime():
    return AdkRuntime()


def _load(idx):
    e = FIXTURES[idx]
    return Case.model_validate(e["case"]), Complaint.model_validate(e["complaint"]), e


def test_implements_interface(runtime):
    assert isinstance(runtime, InvestigationRuntime)
    assert runtime.name == "adk"


def test_coordinator_has_specialists_and_gate(runtime):
    names = [a.name for a in runtime.coordinator.sub_agents]
    assert names == [
        "intake_specialist",
        "evidence_specialist",
        "risk_specialist",
        "policy_specialist",
        "reporting_specialist",
        "human_approval_gate",
    ]


def test_reference_case_matches_expected(runtime):
    case, complaint, entry = _load(0)
    result = runtime.investigate(case, complaint)
    assert isinstance(result, InvestigationResult)
    exp = entry["expected_recommendation"]
    assert result.status == "pending_human_review"
    assert result.recommendation.review_priority.value == exp["review_priority"]
    assert result.recommendation.recommended_route.value == exp["recommended_route"]
    assert result.recommendation.human_review_required is True


def test_outage_and_abstain_cases(runtime):
    case, complaint, _ = _load(3)
    r = runtime.investigate(case, complaint)
    assert r.recommendation.recommended_route == RecommendedRoute.REQUEST_MORE_EVIDENCE

    case, complaint, _ = _load(2)
    r = runtime.investigate(case, complaint)
    assert r.policy.status == "abstain"
    assert r.recommendation.recommended_route == RecommendedRoute.REQUEST_MORE_EVIDENCE


def test_gate_agent_cannot_finalize():
    """The approval gate has no path to a final status."""
    import inspect

    src = inspect.getsource(HumanApprovalGate)
    assert "finalize_case" not in src
    assert "CLOSED" not in src
    assert "pending_human_review" in src


def test_coordinator_cannot_finalize():
    import inspect

    from app.runtimes import adk_runtime

    src = inspect.getsource(adk_runtime)
    assert "finalize_case" not in src
    assert "core.gate" not in src
