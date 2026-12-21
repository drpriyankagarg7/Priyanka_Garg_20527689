"""Read-only access to the synthetic evidence store (data/fixtures.json).

Tools query this module; it never writes. Lookup keys come from the parent
fixture case so each evidence record is reachable by transaction_id or
customer_id.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any, Optional

FIXTURES_PATH = Path(__file__).resolve().parents[2] / "data" / "fixtures.json"


class StoreUnavailableError(Exception):
    """The evidence store could not be read (outage simulation)."""


@lru_cache
def _load() -> tuple[dict[str, Any], ...]:
    try:
        raw = json.loads(FIXTURES_PATH.read_text())
    except Exception as exc:  # missing file, bad JSON, permission, ...
        raise StoreUnavailableError(str(exc)) from exc
    return tuple(raw.get("cases", []))


def find_evidence(
    evidence_type: str,
    *,
    transaction_id: Optional[str] = None,
    customer_id: Optional[str] = None,
) -> Optional[dict[str, Any]]:
    for case in _load():
        if transaction_id and case["case"]["transaction_id"] != transaction_id:
            continue
        if customer_id and case["case"]["customer_id"] != customer_id:
            continue
        for record in case.get("evidence", []):
            if record.get("evidence_type") == evidence_type:
                return record
    return None
