"""Phase 1 unit tests: fixture validation and model safety invariants."""

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.core.models import (
    Case,
    Complaint,
    EvidenceItem,
    PolicyCitation,
    Recommendation,
    RecommendedRoute,
    ReviewPriority,
)

FIXTURES_PATH = Path(__file__).resolve().parents[2] / "data" / "fixtures.json"

FORBIDDEN_ROUTE_TOKENS = {"refund", "freeze", "fraud_confirmed", "fraud-confirmed", "fraud"}


@pytest.fixture(scope="module")
def fixtures() -> dict:
    return json.loads(FIXTURES_PATH.read_text())


def test_fixture_file_has_four_cases(fixtures):
    assert len(fixtures["cases"]) == 4


def test_reference_case_is_present(fixtures):
    ref = fixtures["cases"][0]
    assert ref["case"]["case_id"] == "BFS-FRD-1001"
    assert ref["case"]["customer_id"] == "CUST-1024"
    assert ref["case"]["transaction_id"] == "TXN-98765"


def test_all_fixture_cases_load_into_models(fixtures):
    for entry in fixtures["cases"]:
        case = Case.model_validate(entry["case"])
        complaint = Complaint.model_validate(entry["complaint"])
        assert complaint.case_id == case.case_id

        evidence = [EvidenceItem.model_validate(e) for e in entry["evidence"]]
        assert evidence, "every case must carry evidence records"
        assert all(e.source_id for e in evidence)

        for citation in entry["policy_citations"]:
            PolicyCitation.model_validate(citation)

        recommendation = Recommendation.model_validate(entry["expected_recommendation"])
        assert recommendation.human_review_required is True
        assert isinstance(recommendation.review_priority, ReviewPriority)
        assert isinstance(recommendation.recommended_route, RecommendedRoute)


def test_route_enum_has_no_forbidden_values():
    for route in RecommendedRoute:
        assert not any(token in route.value for token in FORBIDDEN_ROUTE_TOKENS), route.value


def test_human_review_required_cannot_be_false():
    with pytest.raises(ValidationError):
        Recommendation(
            review_priority="low",
            recommended_route="standard_review",
            human_review_required=False,
        )


def test_invalid_id_formats_rejected():
    with pytest.raises(ValidationError):
        Case(
            case_id="BAD-1",
            customer_id="CUST-1024",
            transaction_id="TXN-98765",
            created_at="2026-01-15T09:30:00Z",
        )
