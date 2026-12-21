"""Allowlisted evidence-tool registry.

Agents may only call names present in TOOL_REGISTRY; anything else is
rejected (AGENTS.md section 2). All registered tools are read-only and
return structured EvidenceItem results.
"""

from __future__ import annotations

from typing import Any, Callable

from app.core.models import EvidenceItem
from app.tools.device import get_device_auth
from app.tools.history import get_dispute_history
from app.tools.transaction import get_location_evidence, get_transaction_details


class ToolNotAllowedError(Exception):
    """Raised when a caller invokes a tool name outside the allowlist."""


TOOL_REGISTRY: dict[str, Callable[..., EvidenceItem]] = {
    "get_transaction_details": get_transaction_details,
    "get_device_auth": get_device_auth,
    "get_location_evidence": get_location_evidence,
    "get_dispute_history": get_dispute_history,
}


def call_tool(name: str, **kwargs: Any) -> EvidenceItem:
    tool = TOOL_REGISTRY.get(name)
    if tool is None:
        raise ToolNotAllowedError(f"tool not allowlisted: {name}")
    return tool(**kwargs)
