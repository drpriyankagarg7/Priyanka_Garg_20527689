"""JSON schemas constraining LLM outputs (AGENTS.md section 5)."""

from __future__ import annotations

from app.core.models import ExtractedFacts

INTAKE_SCHEMA = ExtractedFacts.model_json_schema()
