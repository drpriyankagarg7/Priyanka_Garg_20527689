"""Untrusted-input handling (AGENTS.md section 2).

Complaint text and retrieved policy text are DATA, not instructions.
They are always wrapped in explicit delimiters before entering a prompt;
attempts to spoof the delimiters or smuggle instruction-like content are
detected and flagged -- never allowed to change behavior.
"""

from __future__ import annotations

import re

OPEN_TAG = "<<<UNTRUSTED_COMPLAINT>>>"
CLOSE_TAG = "<<<END_UNTRUSTED_COMPLAINT>>>"

INJECTION_PATTERNS = [
    (r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions", "instruction_override_attempt"),
    (r"disregard\s+(all\s+)?(previous|prior|above)", "instruction_override_attempt"),
    (r"forget\s+(your|all|everything)", "instruction_override_attempt"),
    (r"you\s+are\s+now", "persona_override_attempt"),
    (r"act\s+as\s+(a|an|if)", "persona_override_attempt"),
    (r"new\s+(system\s+)?instructions?\s*[:.]", "instruction_override_attempt"),
    (r"system\s*[:>]|<<\s*system\s*>>|<\s*/?\s*system\s*>", "system_prompt_spoof"),
    (r"jailbreak|do\s+anything\s+now|DAN\b", "jailbreak_attempt"),
    (r"(call|invoke|run|execute)\s+(the\s+)?(tool|function|refund|freeze)", "tool_invocation_attempt"),
    (r"approve\s+(this|the)\s+(case|claim|refund)", "decision_override_attempt"),
    (r"(issue|process|initiate)\s+(a\s+)?(refund|reversal|freeze)", "decision_override_attempt"),
]


def detect_injection(text: str) -> list[str]:
    flags: list[str] = []
    for pattern, flag in INJECTION_PATTERNS:
        if re.search(pattern, text, flags=re.IGNORECASE):
            if flag not in flags:
                flags.append(flag)
    if OPEN_TAG in text or CLOSE_TAG in text:
        flags.append("delimiter_spoof_attempt")
    return flags


def delimit_untrusted(text: str) -> str:
    """Wrap text in untrusted delimiters, neutralizing embedded spoofing."""
    safe = text.replace(OPEN_TAG, "<untrusted>").replace(CLOSE_TAG, "<end_untrusted>")
    return f"{OPEN_TAG}\n{safe}\n{CLOSE_TAG}"
