"""Complaint Intake / GenAI Assistant agent (shared logic)."""

from __future__ import annotations

from app.core.models import Complaint, ExtractedFacts
from app.genai.intake import run_intake


def run(complaint: Complaint) -> ExtractedFacts:
    return run_intake(complaint)
