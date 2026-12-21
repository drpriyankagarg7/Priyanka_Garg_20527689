"""LangGraph runtime: interface conformance, checkpointer, interrupt, edges."""

import json
from pathlib import Path

import pytest

from app.core.models import Case, Complaint, RecommendedRoute
from app.runtimes.base import InvestigationResult, InvestigationRuntime
from app.runtimes.langgraph_runtime import LangGraphRuntime

FIXTURES = json.loads(
    (Path(__file__).resolve().parents[2] / "data" / "fixtures.json").read_text()
)["cases"]
REPO_ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture()
def runtime(tmp_path):
    return LangGraphRuntime(checkpoint_path=str(tmp_path / "ckpt.db"))


def _load(idx):
    e = FIXTURES[idx]
    return Case.model_validate(e["case"]), Complaint.model_validate(e["complaint"]), e


def test_implements_interface(runtime):
    assert isinstance(runtime, InvestigationRuntime)
    assert runtime.name == "langgraph"


def test_reference_case_matches_expected(runtime):
    case, complaint, entry = _load(0)
    result = runtime.investigate(case, complaint)
    assert isinstance(result, InvestigationResult)
    assert result.status == "pending_human_review"
    exp = entry["expected_recommendation"]
    assert result.recommendation.review_priority.value == exp["review_priority"]
    assert result.recommendation.recommended_route.value == exp["recommended_route"]
    assert result.recommendation.human_review_required is True


def test_graph_interrupts_before_human_review(runtime):
    case, complaint, _ = _load(0)
    runtime.investigate(case, complaint)
    snap = runtime.graph.get_state(
        {"configurable": {"thread_id": case.case_id}}
    )
    assert "human_review" in snap.next  # paused, not finalized
    assert case.status != "closed"


def test_checkpointer_persists_state(runtime, tmp_path):
    case, complaint, _ = _load(0)
    runtime.investigate(case, complaint)
    assert (tmp_path / "ckpt.db").exists()
    snap = runtime.graph.get_state({"configurable": {"thread_id": case.case_id}})
    assert snap.values["recommendation"]["recommended_route"] == "priority_review"


def test_outage_case_takes_outage_edge(runtime):
    case, complaint, _ = _load(3)
    result = runtime.investigate(case, complaint)
    assert result.recommendation.recommended_route == RecommendedRoute.REQUEST_MORE_EVIDENCE
    assert any("device_auth" in m for m in result.missing_evidence)


def test_abstain_case_takes_abstain_edge(runtime):
    case, complaint, _ = _load(2)
    result = runtime.investigate(case, complaint)
    assert result.policy.status == "abstain"
    assert result.recommendation.recommended_route == RecommendedRoute.REQUEST_MORE_EVIDENCE


def test_graph_mmd_committed_and_mentions_interrupt():
    path = REPO_ROOT / "graph.mmd"
    assert path.exists()
    content = path.read_text()
    for node in ("intake", "evidence", "risk", "policy", "report", "human_review"):
        assert node in content
    assert "__interrupt" in content
