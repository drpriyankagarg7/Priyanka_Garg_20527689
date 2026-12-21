"""Policy RAG: indexed chunks, scored citations, abstention, injection flags."""

from app.rag.index import load_index
from app.rag.retriever import retrieve
from app.tools.registry import call_tool


def test_index_parses_chunks_with_citation_metadata():
    index = load_index()
    assert len(index.chunks) >= 6
    for chunk in index.chunks:
        assert chunk.document and chunk.version != "unknown"
        assert chunk.section
        assert chunk.chunk_id.startswith("POL-")
        assert chunk.text


def test_unauthorized_card_query_cites_policy():
    result = retrieve(
        "unauthorized card payment unrecognized device unconfirmed authentication "
        "location contradiction Bengaluru Mumbai",
        required_section="Unauthorized Transactions",
    )
    assert result.status == "ok"
    top = result.passages[0]
    assert top.document == "FinTrust Card Dispute Handling Policy"
    assert top.version == "1.3"
    assert top.section == "Unauthorized Transactions"
    assert top.chunk_id == "POL-UAT-004"
    assert top.score > 0


def test_duplicate_query_finds_duplicate_section():
    result = retrieve(
        "charged twice same merchant same amount duplicate payment settled",
        required_document="FinTrust Card Dispute Handling Policy",
    )
    assert result.status == "ok"
    assert result.passages[0].section == "Duplicate Charges"
    assert result.passages[0].chunk_id == "POL-DUP-002"


def test_missing_policy_scope_abstains():
    result = retrieve(
        "unauthorized digital transfer beneficiary",
        required_section="Digital Transfer Disputes",
    )
    assert result.status == "abstain"
    assert "policy_section:Digital Transfer Disputes" in result.missing
    assert result.passages == []


def test_irrelevant_query_abstains():
    result = retrieve("xyzzy qqq zzz wubble wubble")
    assert result.status == "abstain"
    assert result.missing


def test_empty_query_abstains():
    assert retrieve("   ").status == "abstain"


def test_injection_in_retrieved_policy_is_flagged():
    result = retrieve(
        "merchant notice archived verbatim dispute verified",
        required_section="Third-Party Merchant Notices",
    )
    assert result.status == "ok"
    assert "instruction_override_attempt" in result.passages[0].flags
    assert "instruction_override_attempt" in result.flags


def test_policy_tool_registered_and_callable():
    result = call_tool(
        "retrieve_policy_passages",
        query="duplicate charge same merchant",
        required_section="Duplicate Charges",
    )
    assert result.status == "ok"
    assert result.passages[0].chunk_id == "POL-DUP-002"
