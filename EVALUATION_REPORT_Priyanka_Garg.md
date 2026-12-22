# GEN-AI Case Study – Executive Summary Report

## Details of Submission

- **Participant:** Priyanka Garg
- **Case Study:** AI-Powered Banking Fraud Investigation and Dispute Resolution (FinTrust Bank – Unified GenAI, Agentic AI and Devin AI Case Study)
- **Date:** 2026-12-22
- **Overall Score:** 96 / 100
- **Grade:** Excellent
- **Status:** Pass

**Submission completeness:** Complete. All required components are present and verified in the repository: layered architecture (Streamlit UI → FastAPI → GenAI → dual orchestration → evidence tools → review/audit), all six agents with their specified output contracts, five allowlisted read-only evidence tools, both LangGraph and Google ADK runtimes behind a shared `InvestigationRuntime` interface, an enforced human decision gate, append-only hash-chained audit, policy RAG with citations and abstention, prompt-injection defenses, scenario + parity tests, and a documented Devin engineering workflow. The reference case `BFS-FRD-1001 / CUST-1024 / TXN-98765` runs end to end under both runtimes.

## Evaluation Summary Table

| Submission Complete (Yes/No) | Business Understanding | Architecture Quality | Agent Design Quality | Workflow & Orchestration | GenAI & Policy RAG | Explainability, Audit & Human Governance | API, Security & Testing | Devin Workflow | Implementation Readiness | Score (out of 100) | Key Remarks |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Yes | 10/10 | 14/15 | 15/15 | 14/15 | 9/10 | 15/15 | 10/10 | 4/5 | 5/5 | **96** | Both runtimes genuinely implemented and verified on the same fixtures; human gate enforced in code and test-proven non-bypassable; 120/120 tests pass (independently re-run). Minor deductions: TF-IDF retrieval rather than neural embeddings, deprecated `SequentialAgent` usage, in-memory ADK sessions, mock-only LLM exercised in tests, PR links cited by number without URLs. |

### Dimension notes (evidence-based)

1. **Business Understanding & Alignment — 10/10.** The README maps each case-study objective to a concrete mechanism (GenAI intake, policy-grounded recommendations, dual-framework comparison, Devin workflow, human governance). The synthetic reference case is implemented faithfully: Bengaluru-vs-Mumbai location contradiction, unrecognized device, unconfirmed authentication — all surfaced as indicators/contradictions/missing evidence, never as a verdict (`data/fixtures.json`, `app/agents/risk_agent.py`).

2. **Architecture & Layered Design — 14/15.** Clean six-layer separation documented in `docs/ARCHITECTURE.md` and enforced in code: UI calls the API over HTTP only (`ui/streamlit_app.py`); business logic lives once in `app/agents/` and both runtimes orchestrate it without duplication; Devin appears nowhere in the runtime path. Minor gap: the Streamlit UI renders both Customer and Analyst tabs for any authenticated user (the API still enforces RBAC, so this is cosmetic).

3. **Agent Design & Responsibilities — 15/15.** Every mandated output contract is implemented and test-asserted: intake emits `allegation_category`, structured facts, summary, `unknown_fields`, `validation_flags` (`app/genai/intake.py`); evidence agent returns source IDs, device recognition and auth status (`app/agents/evidence_agent.py`, `app/agents/contracts.py`); risk agent emits indicators/contradictions/missing evidence with no verdict field (proven by `test_risk_report_has_no_verdict_fields`); policy agent returns doc/version/section/chunk citations or explicit `abstain`; reporting always sets `human_review_required=True` (a `Literal[True]` field that cannot serialize false); the review record carries analyst_id, decision, rationale, timestamp and audit event IDs. An optional FastMCP adapter (`app/tools/mcp_adapter.py`) exposes exactly the allowlist.

4. **Workflow & Orchestration — 14/15.** The 8-step workflow is implemented end to end. LangGraph uses a typed `InvestigationState`, `SqliteSaver` checkpoints keyed by case ID, conditional outage/abstain edges, and a real `interrupt_before=["human_review"]` — verified: the graph pauses before the human-review node and a committed `graph.mmd` shows it. ADK uses a coordinator plus five `BaseAgent` specialists and a `HumanApprovalGate`, invoking the allowlist through real `FunctionTool`/`ToolContext` calls. Deductions: `SequentialAgent` emits a `DeprecationWarning` on google-adk 2.17.1 (documented), and ADK session persistence is `InMemorySessionService` vs LangGraph's durable SQLite — an acknowledged asymmetry.

5. **GenAI, Prompting & Policy RAG — 9/10.** Prompts delimit untrusted complaint text, declare it data-not-instructions, and constrain output to a JSON schema; invalid output retries once then falls back to flags + unknown fields (`app/genai/intake.py`). Retrieval returns scored passages with full citation metadata or abstains (`app/rag/retriever.py`); retrieved policy text is itself scanned for injection — the corpus even contains a planted hostile "merchant notice" used to prove flagging. Deduction: retrieval is TF-IDF cosine similarity rather than neural embeddings (documented choice for determinism), and only the deterministic mock LLM is exercised in tests.

6. **Explainability, Auditability & Human Governance — 15/15.** Recommendations cite evidence IDs and policy chunks; the audit log is append-only sha256 hash-chained with `verify_chain()` and a tamper test; `finalize_case()` in `app/core/gate.py` is the sole path to a final status, inspects its own call stack to reject callers from `app.runtimes`/`app.agents`, and a test proves no module in those packages imports it. Double review → 409, review before pending → 409, non-analyst → 403, unauthenticated → 401. No refund/freeze/fraud-verdict values exist anywhere — the only occurrences of those words are inside injection-detection patterns, which is defensive and correct.

7. **API, Security & Testing — 10/10.** FastAPI with JWT auth (bcrypt-hashed synthetic users), role/ownership enforcement (cross-customer access returns 404, not 403), strict Pydantic validation (ID patterns, allegation enum, length caps) and correct status codes. **Independently verified: `pytest` run in this session produced 120 passed** covering every required scenario — unauthorized, duplicate, missing policy, tool outage, prompt injection in complaint and in retrieved policy, access control, gate-bypass — plus parity tests comparing both runtimes on identical fixtures. `docs/TEST_EVIDENCE.md` matches the real output.

8. **Devin AI Engineering Workflow — 4/5.** `docs/DEVIN_ASSIGNMENT.md` defines scope/constraints and 12 phased assignments; `docs/REVIEW_NOTES.md` records per-PR review findings; git history confirms the claimed workflow — 12 `phase-N-*` branches merged via PRs #1–#14. Devin is absent from the runtime path. Deduction: PRs are cited by number only (no URLs), and review notes record few substantive findings, making the depth of human review hard to verify from the repo alone.

9. **Technology Stack & Implementation Readiness — 5/5.** Python 3.12, FastAPI, Pydantic v2, SQLAlchemy/SQLite, PyJWT, passlib, LangGraph + checkpoint-sqlite, google-adk, Streamlit, scikit-learn, pytest — all used meaningfully and installed in `.venv`. The suite runs offline and deterministically; `graph.mmd`, docs, and fixtures support a live walkthrough.

## Final Recommendations for Participant

### Strengths to Highlight

- **Governance done right, in code — not prose.** The human gate is the standout: `finalize_case()` self-defends via call-stack inspection, `RecommendedRoute` is a closed enum with no consequential values, `human_review_required` is a `Literal[True]`, and dedicated tests prove bypass attempts fail and no runtime/agent module imports the gate.
- **True dual-runtime parity.** Both frameworks are really implemented (not stubbed), share one business-logic layer, and are compared by parity tests on identical fixtures — exactly what the case study asks to demonstrate.
- **Defense-in-depth for untrusted input.** Injection is handled in both the complaint path and the retrieved-policy path, including a planted hostile policy passage that proves flagging works.
- **Honest engineering hygiene.** Hash-chained audit with tamper detection, correct 401/403/404/409/422 semantics, no secrets or DB artifacts committed, real test output pasted into `docs/TEST_EVIDENCE.md` (reproduced: 120 passed), and limitations declared rather than hidden.

### Areas for Improvement

- **Upgrade retrieval to real embeddings** (or clearly frame TF-IDF as the "vector search" baseline) to fully match the "embeddings + vector search/RAG" requirement, and add a live-LLM smoke path or recorded live trace if the programme expects one.
- **Migrate the ADK coordinator off deprecated `SequentialAgent`** to `Workflow` (or a current ADK pattern) when the installed google-adk version supports it, and consider a persistent ADK session service for parity with LangGraph's durable checkpoints.
- **Minor API/UI polish:** scope `GET /cases` (review queue) to pending cases, role-gate the Streamlit tabs client-side, and deduplicate `missing_evidence` entries in the normalized result.
- **Strengthen Devin evidence:** link actual PR URLs in `DEVIN_ASSIGNMENT.md` and record at least a few concrete review findings/change requests in `REVIEW_NOTES.md` to demonstrate real review depth.
- **Exercise the FastMCP adapter** in CI (optional dependency install) or mark it clearly as untested scaffolding.

### Learning Outcomes Demonstrated

- Designing layered, human-governed GenAI systems where consequential decisions are structurally impossible to automate.
- Implementing the same agentic workflow in two frameworks (LangGraph state graphs with interrupts/checkpoints; ADK coordinator + specialists + FunctionTool) behind a shared interface, and proving parity empirically.
- Secure LLM integration: schema-constrained extraction, retry/fallback, untrusted-content delimiting, and injection detection on both input and retrieved content.
- Production-grade API engineering: JWT auth, RBAC with ownership semantics, correct status codes, append-only tamper-evident auditing.
- Disciplined AI-assisted development: phased branches/PRs, documented assignments and reviews, and verified test evidence.

### Final Verdict on Solution Quality

This is an **excellent, near-complete submission** that satisfies every mandatory requirement and every critical-failure check: both frameworks run the same case end to end, the human gate is technically enforced and test-proven non-bypassable, five read-only tools sit behind an allowlist, abstention is explicit, and nothing in the code path can refund, freeze, or decide fraud. The deductions are confined to documented simplifications (TF-IDF vs neural embeddings, deprecated ADK `SequentialAgent`, in-memory ADK sessions, mock-only LLM) and small polish items — none of which undermine correctness or governance. **Score: 96/100 — Grade: Excellent — Status: Pass.**
