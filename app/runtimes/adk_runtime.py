"""Google ADK implementation of InvestigationRuntime.

Coordinator (SequentialAgent) delegates to specialist BaseAgent
subclasses that orchestrate the shared app/agents logic; the evidence
specialist invokes the allowlisted registry through ADK FunctionTool
wrappers. A final HumanApprovalGate specialist stops every run in
pending_human_review -- the coordinator cannot finalize a case, and
app/core/gate.py would reject it regardless.
"""

from __future__ import annotations

import asyncio
from typing import Any, AsyncGenerator, Callable, ClassVar, Optional

from google.adk.agents import BaseAgent, SequentialAgent
from google.adk.agents.invocation_context import InvocationContext
from google.adk.events import Event, EventActions
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.adk.tools import FunctionTool
from google.adk.tools.tool_context import ToolContext
from google.genai import types
from sqlalchemy.orm import Session

from app.agents import evidence_agent, intake_agent, policy_agent, reporting, risk_agent
from app.agents.contracts import EvidenceBundle, RiskReport
from app.core import audit
from app.core.models import Case, Complaint, ExtractedFacts, Recommendation
from app.rag.retriever import PolicyRetrievalResult
from app.runtimes.base import InvestigationResult, InvestigationRuntime
from app.tools.registry import TOOL_REGISTRY

APP_NAME = "fintrust-investigation"


def _delta_event(author: str, delta: dict[str, Any]) -> Event:
    return Event(author=author, actions=EventActions(state_delta=delta))


class _Specialist(BaseAgent):
    """Base for deterministic specialists; writes session-state deltas."""

    model_config = {"extra": "allow", "arbitrary_types_allowed": True}
    audit_hook: Optional[Callable[[str, str, dict], None]] = None

    def _audit(self, ctx: InvocationContext, action: str, payload: dict) -> None:
        if self.audit_hook:
            self.audit_hook(ctx.session.state["case"]["case_id"], action, payload)


class IntakeSpecialist(_Specialist):
    async def _run_async_impl(
        self, ctx: InvocationContext
    ) -> AsyncGenerator[Event, None]:
        complaint = Complaint.model_validate(ctx.session.state["complaint"])
        facts = intake_agent.run(complaint)
        self._audit(ctx, "intake_completed", {"flags": facts.validation_flags})
        yield _delta_event(self.name, {"facts": facts.model_dump(mode="json")})


class EvidenceSpecialist(_Specialist):
    """Gathers evidence by invoking allowlisted tools via ADK FunctionTool."""

    TOOL_ARGS: ClassVar[dict[str, str]] = {
        "get_transaction_details": "transaction_id",
        "get_device_auth": "transaction_id",
        "get_location_evidence": "transaction_id",
        "get_dispute_history": "customer_id",
    }

    async def _run_async_impl(
        self, ctx: InvocationContext
    ) -> AsyncGenerator[Event, None]:
        case = ctx.session.state["case"]
        bundle_kwargs: dict[str, Any] = {}
        for tool_name, arg_name in self.TOOL_ARGS.items():
            fn = TOOL_REGISTRY[tool_name]  # allowlist enforced: unlisted -> KeyError
            tool = FunctionTool(func=fn)
            raw = await tool.run_async(
                args={arg_name: case[arg_name]},
                tool_context=ToolContext(invocation_context=ctx),
            )
            bundle_kwargs[_SLOT[tool_name]] = raw
        bundle = EvidenceBundle.model_validate(
            {k: v for k, v in bundle_kwargs.items()}
        )
        self._audit(ctx, "evidence_gathered", {"source_ids": bundle.source_ids()})
        yield _delta_event(
            self.name,
            {
                "evidence": bundle.model_dump(mode="json"),
                "outage": bool(bundle.unavailable()),
                "missing_evidence": [
                    f"{i.evidence_type}:{i.source_id}" for i in bundle.unavailable()
                ],
            },
        )


_SLOT = {
    "get_transaction_details": "transaction",
    "get_device_auth": "device_auth",
    "get_location_evidence": "location",
    "get_dispute_history": "dispute_history",
}


class RiskSpecialist(_Specialist):
    async def _run_async_impl(
        self, ctx: InvocationContext
    ) -> AsyncGenerator[Event, None]:
        complaint = Complaint.model_validate(ctx.session.state["complaint"])
        bundle = EvidenceBundle.model_validate(ctx.session.state["evidence"])
        risk = risk_agent.run(complaint, bundle)
        self._audit(ctx, "risk_assessed", {"indicators": risk.observed_indicators})
        yield _delta_event(self.name, {"risk": risk.model_dump(mode="json")})


class PolicySpecialist(_Specialist):
    async def _run_async_impl(
        self, ctx: InvocationContext
    ) -> AsyncGenerator[Event, None]:
        complaint = Complaint.model_validate(ctx.session.state["complaint"])
        bundle = EvidenceBundle.model_validate(ctx.session.state["evidence"])
        summary = ExtractedFacts.model_validate(ctx.session.state["facts"]).summary
        result = policy_agent.run(complaint, bundle, summary)
        self._audit(
            ctx,
            "policy_retrieved" if result.status == "ok" else "policy_abstained",
            {"missing": result.missing, "flags": result.flags},
        )
        missing = ctx.session.state.get("missing_evidence", [])
        if result.status == "abstain":
            missing = missing + result.missing
        yield _delta_event(
            self.name,
            {
                "policy": result.model_dump(mode="json"),
                "abstained": result.status == "abstain",
                "missing_evidence": missing,
            },
        )


class ReportingSpecialist(_Specialist):
    async def _run_async_impl(
        self, ctx: InvocationContext
    ) -> AsyncGenerator[Event, None]:
        rec = reporting.build_recommendation(
            EvidenceBundle.model_validate(ctx.session.state["evidence"]),
            RiskReport.model_validate(ctx.session.state["risk"]),
            PolicyRetrievalResult.model_validate(ctx.session.state["policy"]),
        )
        self._audit(
            ctx,
            "recommendation_generated",
            {"priority": rec.review_priority.value, "route": rec.recommended_route.value},
        )
        yield _delta_event(
            self.name, {"recommendation": rec.model_dump(mode="json")}
        )


class HumanApprovalGate(_Specialist):
    """Application-level approval gate: always stops at pending review.

    Only the API gate (POST /cases/{id}/review) can set an approval and
    finalize; this agent never does. If 'analyst_approved' were somehow
    present it would still only mark readiness -- finalization lives
    outside all runtimes.
    """

    async def _run_async_impl(
        self, ctx: InvocationContext
    ) -> AsyncGenerator[Event, None]:
        self._audit(ctx, "pending_human_review", {})
        yield _delta_event(
            self.name,
            {
                "status": "pending_human_review",
                "awaiting_analyst_approval": not ctx.session.state.get(
                    "analyst_approved", False
                ),
            },
        )


class AdkRuntime(InvestigationRuntime):
    name = "adk"

    def __init__(
        self,
        session: Optional[Session] = None,
        actor: str = "adk-runtime",
    ) -> None:
        self._db = session
        self._actor = actor

        def _audit_hook(case_id: str, action: str, payload: dict) -> None:
            if self._db is not None:
                audit.write_event(
                    self._db,
                    actor=self._actor,
                    action=action,
                    case_id=case_id,
                    payload=payload,
                )
                self._db.commit()

        self.coordinator = SequentialAgent(
            name="fraud_investigation_coordinator",
            description=(
                "Coordinates specialist agents to assemble a case for human "
                "review. It cannot finalize cases."
            ),
            sub_agents=[
                IntakeSpecialist(name="intake_specialist", audit_hook=_audit_hook),
                EvidenceSpecialist(name="evidence_specialist", audit_hook=_audit_hook),
                RiskSpecialist(name="risk_specialist", audit_hook=_audit_hook),
                PolicySpecialist(name="policy_specialist", audit_hook=_audit_hook),
                ReportingSpecialist(name="reporting_specialist", audit_hook=_audit_hook),
                HumanApprovalGate(name="human_approval_gate", audit_hook=_audit_hook),
            ],
        )

    async def _run(self, case: Case, complaint: Complaint) -> dict[str, Any]:
        service = InMemorySessionService()
        adk_session = await service.create_session(
            app_name=APP_NAME,
            user_id="system",
            state={
                "case": case.model_dump(mode="json"),
                "complaint": complaint.model_dump(mode="json"),
            },
        )
        runner = Runner(
            app_name=APP_NAME,
            agent=self.coordinator,
            session_service=service,
        )
        message = types.Content(
            role="user", parts=[types.Part(text=f"investigate {case.case_id}")]
        )
        async for _ in runner.run_async(
            user_id="system", session_id=adk_session.id, new_message=message
        ):
            pass
        final = await service.get_session(
            app_name=APP_NAME, user_id="system", session_id=adk_session.id
        )
        return final.state

    def investigate(self, case: Case, complaint: Complaint) -> InvestigationResult:
        state = asyncio.run(self._run(case, complaint))
        rec = Recommendation.model_validate(state["recommendation"])
        return InvestigationResult(
            case_id=case.case_id,
            facts=ExtractedFacts.model_validate(state["facts"]),
            evidence=EvidenceBundle.model_validate(state["evidence"]),
            risk=RiskReport.model_validate(state["risk"]),
            policy=PolicyRetrievalResult.model_validate(state["policy"]),
            recommendation=rec,
            missing_evidence=state.get("missing_evidence", []) + rec.missing_evidence,
        )
