"""Allowlisted evidence-tool registry.

Agents may only call names present in TOOL_REGISTRY; anything else is
rejected (AGENTS.md section 2). All registered tools are read-only and
return structured results (EvidenceItem or PolicyRetrievalResult).
"""

from __future__ import annotations

from typing import Any, Callable, Optional, Union

from app.core.models import EvidenceItem
from app.rag.retriever import PolicyRetrievalResult, retrieve
from app.tools.device import get_device_auth
from app.tools.history import get_dispute_history
from app.tools.transaction import get_location_evidence, get_transaction_details


class ToolNotAllowedError(Exception):
    """Raised when a caller invokes a tool name outside the allowlist."""


ToolResult = Union[EvidenceItem, PolicyRetrievalResult]


def retrieve_policy_passages(
    query: str,
    required_document: Optional[str] = None,
    required_section: Optional[str] = None,
) -> PolicyRetrievalResult:
    return retrieve(
        query,
        required_document=required_document,
        required_section=required_section,
    )


TOOL_REGISTRY: dict[str, Callable[..., ToolResult]] = {
    "get_transaction_details": get_transaction_details,
    "get_device_auth": get_device_auth,
    "get_location_evidence": get_location_evidence,
    "get_dispute_history": get_dispute_history,
    "retrieve_policy_passages": retrieve_policy_passages,
}


def call_tool(name: str, **kwargs: Any) -> ToolResult:
    tool = TOOL_REGISTRY.get(name)
    if tool is None:
        raise ToolNotAllowedError(f"tool not allowlisted: {name}")
    return tool(**kwargs)
