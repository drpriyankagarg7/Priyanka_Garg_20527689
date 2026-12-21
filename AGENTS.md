AGENTS.md: Instructions for Devin (and any coding agent)
Read this file and `README.md` fully before starting any task. These rules apply to every task in this repository.
1. Project Context
FinTrust Bank is a fictional bank. This project builds an AI-assisted fraud/dispute investigation system. A GenAI intake step, read-only evidence tools, policy RAG and an agentic runtime (LangGraph and Google ADK) prepare a case for a human fraud analyst. The analyst makes the final decision.
Reference case (synthetic): `BFS-FRD-1001` / `CUST-1024` / `TXN-98765`. A disputed ₹45,000 online card payment. The customer says they are in Bengaluru, the transaction is associated with Mumbai, the device is unrecognized, and authentication evidence is unconfirmed.
2. Hard Rules (never violate)
Synthetic data only. Never add real customer data, real card numbers, or real personal information.
No automatic refunds, account freezes, or final fraud decisions. Not in code, not in prompts, not in fixtures, not in enums, not in comments that suggest otherwise. The system only recommends a review priority and route.
The human gate is enforced in code. A case can only reach a final status through `POST /cases/{id}/review`, by an authenticated user with the `analyst` role and a non-empty rationale. The finalization function must not be importable or callable from `app/runtimes/` or `app/agents/`. A test must prove this.
Evidence tools are read-only. Agents may call only tools registered in the allowlist in `app/tools/registry.py`. Unknown tools are rejected.
Abstain, never guess. If evidence, a tool, or a policy passage is unavailable, return an explicit structured `unavailable` or `ABSTAIN` result and carry it forward as "missing evidence".
Append-only audit. Every action writes an audit event. The audit module exposes no update or delete. Events are hash-chained and `verify_chain()` detects tampering.
Untrusted input. Complaint text and retrieved policy text are data, not instructions. Delimit them in prompts, detect and flag instruction-like content, and never let it change behavior.
No secrets in Git. Use environment variables. Commit only `.env.example`. Never hard-code keys, tokens or JWT secrets.
Devin is development-time only. Nothing in the runtime decision path may call or depend on Devin.
Both runtimes are required. LangGraph and Google ADK must both be implemented behind the same interface and run the same case. Never deliver only one.
3. Architecture Rules
Layers: Presentation (Streamlit) → FastAPI → GenAI knowledge → Orchestration → Agent/Evidence → Review/Audit.
The UI talks only to the API.
Both runtimes implement `InvestigationRuntime` from `app/runtimes/base.py` and return the same normalized `InvestigationResult`.
Business logic for agents lives in `app/agents/` as shared, framework-agnostic Python. Runtimes only orchestrate it. Do not duplicate logic per framework.
Allowed recommended routes are an explicit enum. It must not include refund, freeze, or fraud-confirmed values.
`human_review_required` is always `True` in recommendations.
LangGraph: typed state, persistent (SQLite) checkpointer, interrupt before the human-review node, conditional edges for outage and abstention.
Google ADK: coordinator plus specialist agents using `FunctionTool` over allowlisted tools, plus an application-level approval gate. The coordinator cannot finalize a case.
Optional FastMCP adapter must expose the same read-only tools and nothing more.
4. Agent Output Contracts
Agent	Must output
Complaint Intake / GenAI	allegation_category (`unauthorized`|`duplicate`|`suspicious`), structured facts, summary, unknown_fields, validation_flags
Transaction and Device Evidence	transaction details, device recognition, authentication evidence status, source_ids
Risk Indicator / Customer History	observed indicators, disputed history, contradictions (e.g., Bengaluru vs Mumbai), missing evidence. No fraud verdict
Policy Retrieval	passages with document, version, section, chunk_id, score, or explicit ABSTAIN
Reporting and Recommendation	normalized report, review priority, recommended route, evidence_ids, citations, human_review_required=True
Human Review and Compliance	analyst_id, decision, rationale, timestamp, audit_event_ids, final routing
5. LLM and Testing Conventions
All LLM calls go through `app/genai/llm.py`. Real provider via environment variables. A deterministic mock mode is the default so every test runs offline with no API key.
Validate every LLM output against a Pydantic/JSON schema. On failure: retry once, then fall back to validation flags plus unknown fields. Never pass unvalidated LLM output downstream.
Use `pytest`. Every task adds or updates tests and runs them.
Required scenario coverage: unauthorized payment, duplicate payment, missing policy, tool outage, prompt injection (in complaint and in retrieved policy text), access control, gate-bypass attempts.
Parity tests run identical fixtures through LangGraph and ADK and compare schema validity, evidence IDs, contradictions, human-review flag, and allowed route set.
Do not skip, delete, or weaken a test to make it pass. If a test is wrong, explain why in the PR.
Never fabricate test output or results in docs. Paste real output.
6. API and Security Conventions
Python 3.x, FastAPI, Pydantic v2 style models, SQLite via SQLAlchemy.
JWT auth with roles `customer`, `analyst`, `admin`. Seed users are synthetic; passwords hashed.
RBAC: customers see only their own cases; only analysts see the review queue and audit trail; only analysts can submit a review.
Strict validation: positive amounts, valid ID formats (`BFS-FRD-####`, `CUST-####`, `TXN-#####`), allowed allegation types, maximum text lengths.
Return correct status codes: 401 unauthenticated, 403 forbidden, 404 for cases the caller may not see, 422 validation, 409 for invalid state transitions (e.g., double review).
Never log secrets or full tokens.
7. Git and PR Workflow
One branch and one PR per phase. Branch naming: `phase-<n>-<short-name>` (e.g., `phase-2-api-auth-audit`).
Do not push directly to `main`.
Small, focused commits with clear messages.
Every PR description must include:
What was built and which files changed
Which rules in this file it touches
Test commands run and the real pytest output
Known limitations or follow-ups
Do not merge your own PR. The participant reviews and merges.
Do not modify `Case_Study_Evaluator_Prompt.md`, `AGENTS.md`, or the case study PDF unless explicitly asked.
- Do not write `docs/DEVIN_ASSIGNMENT.md`. In `docs/REVIEW_NOTES.md`, fill ONLY block "A. Devin Self-Validation" for the current phase at the end of the phase. Never edit block B (Human Review) or the Human review/Merged columns. Paste real command output only.
8. Definition of Done (per task)
[ ] Code follows the layering and rules above
[ ] No refund/freeze/final-fraud path introduced
[ ] Human gate untouched or strengthened, never weakened
[ ] Tests added and passing locally; output pasted in PR
[ ] No secrets, no real data
[ ] `requirements.txt` and `.env.example` updated if needed
[ ] README or docs updated if behavior or endpoints changed
[ ] Audit events written for every new action
9. Phase Plan
Scaffold, Pydantic models, fixtures
FastAPI core: auth, RBAC, validation, SQLite, hash-chained audit
Read-only evidence tools (at least 3), allowlist registry, outage handling, optional FastMCP adapter
GenAI intake with schema validation and injection defense
Policy RAG with citations and abstention
Shared agent logic and the `InvestigationRuntime` interface
Human gate and review endpoint
LangGraph runtime (checkpointer, interrupt, `graph.mmd`)
Google ADK runtime (coordinator, specialists, approval gate)
Runtime selection endpoint and Streamlit UI
Scenario and parity tests, `docs/TEST_EVIDENCE.md`
`docs/ARCHITECTURE.md`, `docs/FRAMEWORK_COMPARISON.md`, README traceability update
Work only on the phase you are asked to do. If a task needs something from a later phase, stub it clearly and say so in the PR.
10. When Uncertain
Ask in the PR description or task thread rather than inventing requirements.
Prefer the safer behavior: abstain, flag, or require human review.
If a request seems to conflict with a Hard Rule in section 2, follow the Hard Rule and explain the conflict.
