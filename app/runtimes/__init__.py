"""Runtime selection: both runtimes behind the same interface."""

from __future__ import annotations

from typing import Optional

from sqlalchemy.orm import Session

from app.runtimes.adk_runtime import AdkRuntime
from app.runtimes.base import InvestigationRuntime
from app.runtimes.langgraph_runtime import LangGraphRuntime

RUNTIMES = ("langgraph", "adk")


def get_runtime(name: str, session: Optional[Session] = None) -> InvestigationRuntime:
    if name == "langgraph":
        return LangGraphRuntime(session=session)
    if name == "adk":
        return AdkRuntime(session=session)
    raise ValueError(f"unknown runtime: {name}")
