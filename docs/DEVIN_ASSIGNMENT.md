# Devin AI Engineering Assignment — FinTrust Fraud Investigation

Participant: Priyanka Garg
Devin was used as a development-time engineering assistant only. It is not
part of the runtime decision path (AGENTS.md §2). All work was split into
phases; each phase = one branch + one PR, human-reviewed and merged by the
participant.

## Scope & constraints given to Devin (applies to every task)

- Synthetic data only; no real customer/card data.
- No automatic refunds, account freezes, or final fraud decisions — the
  system only recommends review priority + route; a human analyst decides.
- Human gate enforced in code: final status only via
  `POST /cases/{id}/review` by an `analyst` with non-empty rationale;
  `finalize_case` must not be callable from `app/runtimes/` or `app/agents/`.
- Evidence tools read-only, allowlist registry only; unknown tools rejected.
- Abstain, never guess: explicit `unavailable` / `ABSTAIN` for missing
  evidence or policy.
- Append-only hash-chained audit; no update/delete; `verify_chain()`.
- Untrusted input (complaint + retrieved policy text) delimited; injection
  detected and flagged.
- No secrets in git; env vars only; `LLM_MODE=mock` default.
- Both LangGraph and Google ADK behind `InvestigationRuntime`.
- pytest for every phase; real output pasted in each PR.

## Phase-by-phase assignments

### Phase 1 — Scaffold, models, fixtures (PR #1 / merged as #2)
- Task: repo layout per README §10, Pydantic v2 contracts
  (`Case`, `Complaint`, `ExtractedFacts`, `EvidenceItem`, `PolicyCitation`,
  `Recommendation`, `ReviewDecision`, `AuditEvent`), `data/fixtures.json`
  with 4 synthetic cases, config files.
- Constraints: `RecommendedRoute` enum excludes refund/freeze/fraud-final;
  `human_review_required: Literal[True]`; ID-format patterns enforced.
- Result: 6/6 tests pass.

### Phase 2 — FastAPI core: auth, RBAC, validation, audit (PR #3)
- Task: `config.py`, `security.py` (bcrypt + JWT, roles), `db.py`
  (SQLAlchemy + synthetic seed users), `audit.py` (sha256 chain +
  `verify_chain()`, no update/delete), `POST /auth/login`, `POST/GET /cases`,
  `GET /cases/{id}/audit`, `main.py`.
- Constraints: 401/403/404/422 codes; ownership hides cases (404);
  secrets via env only.
- Result: 32/32 tests pass.

### Phase 3 — Read-only evidence tools + allowlist registry (PR #4)
- Task: `_store.py`, `_evidence.py`, `transaction.py`, `device.py`,
  `history.py` (4 tools), `registry.py` allowlist + `ToolNotAllowedError`,
  optional `mcp_adapter.py` (fails closed without fastmcp).
- Constraints: tools return structured `unavailable` on outage/missing —
  never raise or guess.
- Result: 42/42 tests pass.

### Phase 4 — GenAI intake + injection defense (PR #5)
- Task: `llm.py` (single entry; deterministic mock default; live mode via
  env), `schemas.py`, `sanitize.py` (delimiters + injection detection),
  `intake.py` (validate → retry once → fallback flags + unknown_fields).
- Constraints: unvalidated LLM output never flows downstream; untrusted
  text delimited and flagged, never obeyed.
- Result: 51/51 tests pass.

### Phase 5 — Policy RAG with citations + abstention (PR #6)
- Task: 2 synthetic versioned policy docs (chunk_id markers matching
  fixture citations), `index.py` (TF-IDF, offline), `retriever.py`
  (`PolicyRetrievalResult` = ok|abstain + per-passage injection flags),
  `retrieve_policy_passages` added to registry.
- Result: 59/59 tests pass.

### Phase 6 — Shared agent logic + InvestigationRuntime interface (PR #7)
- Task: `app/agents/` (contracts, intake/evidence/risk/policy/reporting,
  pipeline with per-step audit), `app/runtimes/base.py`
  (`InvestigationResult` + abstract `InvestigationRuntime`).
- Constraints: `RiskReport` has no verdict field; priority/route rules
  deterministic and fixture-matched.
- Result: 67/67 tests pass.

### Phase 7 — Human gate + review endpoint (PR #8)
- Task: `app/core/gate.py` (`finalize_case` — stack-inspected callers,
  `GateBypassAttempt`; `mark_pending_human_review`),
  `POST /cases/{id}/review` (analyst-only, 404/409 semantics,
  `needs_more_evidence` → investigating).
- Constraints: tests prove no runtime/agent module imports the gate;
  double review → 409.
- Result: 77/77 tests pass.

### Phase 8 — LangGraph runtime (PR #9)
- Task: `LangGraphRuntime` — typed `InvestigationState`, `SqliteSaver`
  checkpointer (thread per case), conditional edges for outage/abstention,
  `interrupt_before=["human_review"]`, generated `graph.mmd`.
- Result: 84/84 tests pass; verified paused before human_review node.

### Phase 9 — Google ADK runtime (PR #10)
- Task: `AdkRuntime` — `SequentialAgent` coordinator + 5 `BaseAgent`
  specialists + `HumanApprovalGate`; `EvidenceSpecialist` invokes the
  allowlist via real `FunctionTool`/`ToolContext`; no finalize path.
- Result: 90/90 tests pass; output identical to LangGraph on fixtures.

### Phase 10 — Runtime selection endpoint + Streamlit UI (PR #11)
- Task: `get_runtime()` factory, `POST /cases/{id}/investigate?runtime=…`
  (result persisted, gate transition, audited), `ui/streamlit_app.py`
  (API-only, customer + analyst tabs).
- Result: 99/99 tests pass (both runtimes e2e via API).

### Phase 11 — Scenario + parity tests, TEST_EVIDENCE.md (PR #12)
- Task: `tests/scenarios/` — all required scenarios through both runtimes
  (unauthorized, duplicate, missing policy, outage, injection ×2, access
  control, gate-bypass); `tests/parity/` — 4 fixtures × 2 runtimes compared
  on schema, evidence IDs, contradictions, human-review flag, allowed
  routes, policy/missing parity; `docs/TEST_EVIDENCE.md` real output.
- Result: 120/120 tests pass.

### Phase 12 — Docs + traceability (PR #13)
- Task: `docs/ARCHITECTURE.md`, `docs/FRAMEWORK_COMPARISON.md`,
  README §17 traceability ticked.
- Result: 120/120 tests pass.

## Review workflow

- Each PR description contains: what was built + files changed, AGENTS.md
  rules touched, real pytest output, known limitations.
- Participant reviewed and merged every PR; findings tracked in
  `docs/REVIEW_NOTES.md`.
- Test evidence is committed verbatim in `docs/TEST_EVIDENCE.md`
  (120 passed).

## Known limitations

- Mock LLM is deterministic (offline); live-mode behavior differs.
- TF-IDF retrieval (not neural embeddings) — chosen for determinism.
- `SequentialAgent` deprecation warning on google-adk 2.17.1 (replacement
  `Workflow` not yet available).
- Optional FastMCP adapter present but not end-to-end exercised
  (fastmcp not installed).
