"""Parity: identical fixtures through LangGraph and ADK.

Compares schema validity, evidence IDs, contradictions, human-review
flag and allowed route set (AGENTS.md section 5).
"""

import json
from pathlib import Path

import pytest

from app.core.models import Case, Complaint, RecommendedRoute
from app.runtimes import get_runtime
from app.runtimes.base import InvestigationResult

FIXTURES = json.loads(
    (Path(__file__).resolve().parents[2] / "data" / "fixtures.json").read_text()
)["cases"]


@pytest.fixture(scope="module")
def results():
    lg, adk = get_runtime("langgraph"), get_runtime("adk")
    out = []
    for entry in FIXTURES:
        case = Case.model_validate(entry["case"])
        complaint = Complaint.model_validate(entry["complaint"])
        out.append((entry, lg.investigate(case, complaint), adk.investigate(case, complaint)))
    return out


def test_both_return_valid_schema(results):
    for entry, lg_r, adk_r in results:
        assert isinstance(lg_r, InvestigationResult)
        assert isinstance(adk_r, InvestigationResult)
        assert lg_r.case_id == adk_r.case_id == entry["case"]["case_id"]


def test_same_evidence_ids(results):
    for entry, lg_r, adk_r in results:
        assert sorted(lg_r.evidence.source_ids()) == sorted(adk_r.evidence.source_ids())
        assert lg_r.recommendation.evidence_ids == adk_r.recommendation.evidence_ids


def test_same_contradictions(results):
    for _, lg_r, adk_r in results:
        assert lg_r.risk.contradictions == adk_r.risk.contradictions
        assert lg_r.risk.observed_indicators == adk_r.risk.observed_indicators


def test_human_review_flag_always_true(results):
    for _, lg_r, adk_r in results:
        assert lg_r.recommendation.human_review_required is True
        assert adk_r.recommendation.human_review_required is True
        assert lg_r.status == adk_r.status == "pending_human_review"


def test_routes_in_allowed_enum_and_equal(results):
    for _, lg_r, adk_r in results:
        assert lg_r.recommendation.recommended_route == adk_r.recommendation.recommended_route
        assert lg_r.recommendation.recommended_route in set(RecommendedRoute)
        assert lg_r.recommendation.review_priority == adk_r.recommendation.review_priority


def test_policy_status_parity(results):
    for _, lg_r, adk_r in results:
        assert lg_r.policy.status == adk_r.policy.status
        assert [p.chunk_id for p in lg_r.policy.passages] == [
            p.chunk_id for p in adk_r.policy.passages
        ]


def test_missing_evidence_parity(results):
    for _, lg_r, adk_r in results:
        assert sorted(lg_r.missing_evidence) == sorted(adk_r.missing_evidence)
