"""Single LLM entry point (AGENTS.md section 5).

LLM_MODE=mock (default) is deterministic and offline so every test runs
without an API key. LLM_MODE=live posts to an OpenAI-compatible chat
endpoint configured via LLM_API_BASE / LLM_MODEL / LLM_API_KEY.
"""

from __future__ import annotations

import json
import os
import re
from typing import Optional

import httpx

from app.core.config import get_settings


class LLMUnavailableError(Exception):
    """Live mode requested but not configured, or the provider failed."""


def complete(system: str, user: str, *, mode: Optional[str] = None) -> str:
    settings = get_settings()
    mode = (mode or settings.llm_mode).lower()
    if mode == "mock":
        return _mock_complete(system, user)
    if mode == "live":
        return _live_complete(system, user)
    raise LLMUnavailableError(f"unknown LLM_MODE: {mode}")


def _live_complete(system: str, user: str) -> str:
    settings = get_settings()
    if not settings.llm_api_key:
        raise LLMUnavailableError("LLM_MODE=live but LLM_API_KEY is not set")
    base = os.getenv("LLM_API_BASE", "https://api.openai.com/v1")
    model = os.getenv("LLM_MODEL", "gpt-4o-mini")
    try:
        resp = httpx.post(
            f"{base.rstrip('/')}/chat/completions",
            headers={"Authorization": f"Bearer {settings.llm_api_key}"},
            json={
                "model": model,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                "temperature": 0,
            },
            timeout=30,
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"]
    except Exception as exc:
        raise LLMUnavailableError(str(exc)) from exc


def _mock_complete(system: str, user: str) -> str:
    """Deterministic offline completion for the intake contract.

    Extracts the untrusted complaint block, classifies the allegation by
    keywords, and emits schema-shaped JSON. Same input -> same output.
    """
    block = re.search(
        r"<<<UNTRUSTED_COMPLAINT>>>(.*?)<<<END_UNTRUSTED_COMPLAINT>>>",
        user,
        flags=re.DOTALL,
    )
    text = block.group(1).strip() if block else user.strip()
    lower = text.lower()

    if "duplicate" in lower or "twice" in lower or "charged two" in lower:
        category = "duplicate"
    elif any(
        k in lower
        for k in ("not authorize", "did not make", "didn't make", "never made", "unauthorized")
    ):
        category = "unauthorized"
    else:
        category = "suspicious"

    location = re.search(r"\b(Bengaluru|Mumbai|Pune|Chennai|Hyderabad|Delhi)\b", text)
    amount = re.search(r"(?:INR|Rs\.?|₹)\s*([\d,]+)", text)

    return json.dumps(
        {
            "allegation_category": category,
            "facts": {
                "claimed_amount": amount.group(1) if amount else None,
                "customer_reported_location": location.group(1) if location else None,
                "complaint_excerpt": text[:200],
            },
            "summary": text[:240],
            "unknown_fields": [] if block else ["full_complaint_block"],
            "validation_flags": [],
        }
    )
