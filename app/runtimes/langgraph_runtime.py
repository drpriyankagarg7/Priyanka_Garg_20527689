"""LangGraph implementation of InvestigationRuntime.

Typed state graph: intake -> evidence -> [outage?] -> risk -> policy ->
[abstain?] -> report -> human_review -> END. A persistent SQLite
checkpointer records each step; the graph is compiled with
interrupt_before=["human_review"] so every investigation pauses before
the human-review node -- the runtime itself can never finalize a case.
All business logic lives in app/agents/ (shared); nodes only orchestrate.
"""

from __future__ import annotations

import os
import sqlite3
from pathlib import Path
from typing import Any, Optional, TypedDict

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, StateGraph
from sqlalchemy.orm import Session

from app.agents import evidence_agent, intake_agent, policy_agent, reporting, risk_agent
from app.agents.contracts import EvidenceBundle, RiskReport
from app.core import audit
from app.core.models import (
    Case,
    Complaint,
    ExtractedFacts,
    Recommendation,
)
from app.rag.retriever import PolicyRetrievalResult
from app.runtimes.base import InvestigationResult, InvestigationRuntime

DEFAULT_CHECKPOINT_DB = (
    Path(__file__).resolve().parents[2] / "data" / "checkpoints.db"
)


class InvestigationState(TypedDict, total=False):
    case: dict[str, Any]
    complaint: dict[str, Any]
    facts: dict[str, Any]
    evidence: dict[str, Any]
    risk: dict[str, Any]
    policy: dict[str, Any]
    recommendation: dict[str, Any]
    missing_evidence: list[str]
    outage: bool
    abstained: bool


class LangGraphRuntime(InvestigationRuntime):
    name = "langgraph"

    def __init__(
        self,
        checkpoint_path: Optional[str] = None,
        session: Optional[Session] = None,
        actor: str = "langgraph-runtime",
    ) -> None:
        path = checkpoint_path or os.getenv(
            "LANGGRAPH_CHECKPOINT_DB", str(DEFAULT_CHECKPOINT_DB)
        )
        self._conn = sqlite3.connect(path, check_same_thread=False)
        self._checkpointer = SqliteSaver(self._conn)
        self._session = session
        self._actor = actor
        self.graph = self._build()

    # -- graph construction -------------------------------------------------

    def _build(self):
        g = StateGraph(InvestigationState)
        g.add_node("intake", self._intake)
        g.add_node("evidence", self._evidence)
        g.add_node("handle_outage", self._handle_outage)
        g.add_node("risk", self._risk)
        g.add_node("policy", self._policy)
        g.add_node("handle_abstain", self._handle_abstain)
        g.add_node("report", self._report)
        g.add_node("human_review", self._human_review)

        g.set_entry_point("intake")
        g.add_edge("intake", "evidence")
        g.add_conditional_edges(
            "evidence",
            lambda s: "handle_outage" if s["outage"] else "risk",
            {"handle_outage": "handle_outage", "risk": "risk"},
        )
        g.add_edge("handle_outage", "risk")
        g.add_edge("risk", "policy")
        g.add_conditional_edges(
            "policy",
            lambda s: "handle_abstain" if s["abstained"] else "report",
            {"handle_abstain": "handle_abstain", "report": "report"},
        )
        g.add_edge("handle_abstain", "report")
        g.add_edge("report", "human_review")
        g.add_edge("human_review", END)

        return g.compile(
            checkpointer=self._checkpointer,
            interrupt_before=["human_review"],
        )

    # -- helpers ------------------------------------------------------------

    def _audit(self, case_id: str, action: str, payload: dict | None = None) -> None:
        if self._session is not None:
            audit.write_event(
                self._session,
                actor=self._actor,
                action=action,
                case_id=case_id,
                payload=payload,
            )
            self._session.commit()

    @staticmethod
    def _case(state) -> Case:
        return Case.model_validate(state["case"])

    @staticmethod
    def _complaint(state) -> Complaint:
        return Complaint.model_validate(state["complaint"])

    # -- nodes (orchestration only; logic lives in app/agents/) --------------

    def _intake(self, state: InvestigationState) -> dict:
        facts = intake_agent.run(self._complaint(state))
        self._audit(state["case"]["case_id"], "intake_completed",
                    {"flags": facts.validation_flags})
        return {"facts": facts.model_dump(mode="json")}

    def _evidence(self, state: InvestigationState) -> dict:
        bundle = evidence_agent.run(self._case(state), self._complaint(state))
        self._audit(state["case"]["case_id"], "evidence_gathered",
                    {"source_ids": bundle.source_ids()})
        return {
            "evidence": bundle.model_dump(mode="json"),
            "outage": bool(bundle.unavailable()),
            "missing_evidence": [],
        }

    def _handle_outage(self, state: InvestigationState) -> dict:
        bundle = EvidenceBundle.model_validate(state["evidence"])
        missing = [
            f"{i.evidence_type}:{i.source_id}" for i in bundle.unavailable()
        ]
        self._audit(state["case"]["case_id"], "evidence_outage_detected",
                    {"missing": missing})
        return {"missing_evidence": missing}

    def _risk(self, state: InvestigationState) -> dict:
        risk = risk_agent.run(
            self._complaint(state), EvidenceBundle.model_validate(state["evidence"])
        )
        self._audit(state["case"]["case_id"], "risk_assessed",
                    {"indicators": risk.observed_indicators})
        return {"risk": risk.model_dump(mode="json")}

    def _policy(self, state: InvestigationState) -> dict:
        result = policy_agent.run(
            self._complaint(state),
            EvidenceBundle.model_validate(state["evidence"]),
            ExtractedFacts.model_validate(state["facts"]).summary,
        )
        self._audit(
            state["case"]["case_id"],
            "policy_retrieved" if result.status == "ok" else "policy_abstained",
            {"missing": result.missing, "flags": result.flags},
        )
        return {
            "policy": result.model_dump(mode="json"),
            "abstained": result.status == "abstain",
        }

    def _handle_abstain(self, state: InvestigationState) -> dict:
        missing = state.get("missing_evidence", []) + PolicyRetrievalResult.model_validate(
            state["policy"]
        ).missing
        return {"missing_evidence": missing}

    def _report(self, state: InvestigationState) -> dict:
        rec = reporting.build_recommendation(
            EvidenceBundle.model_validate(state["evidence"]),
            RiskReport.model_validate(state["risk"]),
            PolicyRetrievalResult.model_validate(state["policy"]),
        )
        self._audit(
            state["case"]["case_id"],
            "recommendation_generated",
            {
                "priority": rec.review_priority.value,
                "route": rec.recommended_route.value,
            },
        )
        return {"recommendation": rec.model_dump(mode="json")}

    def _human_review(self, state: InvestigationState) -> dict:
        # Marker node: never executes during investigate() because the graph
        # interrupts before it. Finalization happens only via the API gate.
        return {}

    # -- runtime interface --------------------------------------------------

    def investigate(self, case: Case, complaint: Complaint) -> InvestigationResult:
        config = {"configurable": {"thread_id": case.case_id}}
        self.graph.invoke(
            {
                "case": case.model_dump(mode="json"),
                "complaint": complaint.model_dump(mode="json"),
            },
            config,
        )
        snapshot = self.graph.get_state(config)
        values = snapshot.values
        return InvestigationResult(
            case_id=case.case_id,
            facts=ExtractedFacts.model_validate(values["facts"]),
            evidence=EvidenceBundle.model_validate(values["evidence"]),
            risk=RiskReport.model_validate(values["risk"]),
            policy=PolicyRetrievalResult.model_validate(values["policy"]),
            recommendation=Recommendation.model_validate(values["recommendation"]),
            missing_evidence=values.get("missing_evidence", [])
            + Recommendation.model_validate(values["recommendation"]).missing_evidence,
        )

    def mermaid(self) -> str:
        return self.graph.get_graph().draw_mermaid()
