"""Shared agent logic + runtime interface: pipeline on all 4 fixtures."""

import json
from pathlib import Path

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.agents.contracts import RiskReport
from app.agents.pipeline import run_investigation
from app.core.db import AuditEventRow, Base
from app.core.models import Case, Complaint, RecommendedRoute
from app.runtimes.base import InvestigationResult, InvestigationRuntime

FIXTURES = json.loads(
    (Path(__file__).resolve().parents[2] / "data" / "fixtures.json").read_text()
)["cases"]


def _load(idx: int) -> tuple[Case, Complaint, dict]:
    entry = FIXTURES[idx]
    return (
        Case.model_validate(entry["case"]),
        Complaint.model_validate(entry["complaint"]),
        entry["expected_recommendation"],
    )


def test_runtime_interface_is_abstract():
    assert hasattr(InvestigationRuntime, "investigate")
    with pytest.raises(TypeError):
        InvestigationRuntime()


def test_reference_case_full_pipeline():
    case, complaint, expected = _load(0)
    result = run_investigation(case, complaint)

    assert isinstance(result, InvestigationResult)
    assert result.status == "pending_human_review"
    assert result.recommendation.human_review_required is True
    assert result.recommendation.review_priority.value == expected["review_priority"]
    assert result.recommendation.recommended_route.value == expected["recommended_route"]

    # contradictions + indicators, never a verdict
    assert any("Bengaluru" in c and "Mumbai" in c for c in result.risk.contradictions)
    assert "unrecognized_device" in result.risk.observed_indicators
    assert "unconfirmed_authentication" in result.risk.observed_indicators
    assert "authentication_confirmation" in result.missing_evidence
    assert result.policy.status == "ok"
    assert result.recommendation.citations[0].chunk_id == "POL-UAT-004"
    assert set(result.recommendation.evidence_ids) == set(expected["evidence_ids"])


def test_duplicate_case_pipeline():
    case, complaint, expected = _load(1)
    result = run_investigation(case, complaint)
    assert result.recommendation.review_priority.value == "medium"
    assert result.recommendation.recommended_route.value == "standard_review"
    assert "possible_duplicate_settlement" in result.risk.observed_indicators
    assert result.policy.status == "ok"
    assert result.recommendation.citations[0].chunk_id == "POL-DUP-002"


def test_missing_policy_case_abstains_and_carries_missing():
    case, complaint, expected = _load(2)
    result = run_investigation(case, complaint)
    assert result.policy.status == "abstain"
    assert result.recommendation.recommended_route.value == "request_more_evidence"
    assert any("policy" in m for m in result.missing_evidence)
    assert result.recommendation.human_review_required is True


def test_tool_outage_case_carries_unavailable_forward():
    case, complaint, expected = _load(3)
    result = run_investigation(case, complaint)
    assert result.recommendation.recommended_route.value == "request_more_evidence"
    assert result.recommendation.review_priority.value == "high"
    assert any("device_auth" in m for m in result.missing_evidence)
    assert any("dispute_history" in m for m in result.missing_evidence)
    # unavailable evidence is NOT counted in evidence_ids
    assert set(result.recommendation.evidence_ids) == set(expected["evidence_ids"])


def test_risk_report_has_no_verdict_fields():
    forbidden = {"verdict", "fraud", "fraudulent", "guilty", "confirmed_fraud"}
    assert not any(
        f.lower() in forbidden for f in RiskReport.model_fields
    )


def test_all_routes_stay_in_allowed_enum():
    for idx in range(4):
        case, complaint, _ = _load(idx)
        result = run_investigation(case, complaint)
        assert isinstance(result.recommendation.recommended_route, RecommendedRoute)


def test_pipeline_writes_audit_events(tmp_path):
    engine = create_engine(
        f"sqlite:///{tmp_path}/a.db", connect_args={"check_same_thread": False}
    )
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine)()
    case, complaint, _ = _load(0)
    run_investigation(case, complaint, session=session, actor="tester")

    actions = [
        r.action
        for r in session.query(AuditEventRow).order_by(AuditEventRow.seq)
    ]
    assert actions == [
        "intake_completed",
        "evidence_gathered",
        "risk_assessed",
        "policy_retrieved",
        "recommendation_generated",
    ]
    session.close()
