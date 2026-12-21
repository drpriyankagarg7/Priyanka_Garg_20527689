# Architecture — FinTrust Fraud Investigation System

Synthetic-data training system. Every consequential decision is made by a
human analyst; the system only prepares evidence and recommendations.

## Layers (README section 6)

```
Streamlit UI (ui/streamlit_app.py)
        │  HTTP/JSON only — no app imports
FastAPI (app/main.py, app/api/)
  ├─ auth.py   POST /auth/login (JWT)
  ├─ cases.py  POST/GET /cases, GET /cases/{id}/audit,
  │            POST /cases/{id}/investigate?runtime=langgraph|adk
  └─ review.py POST /cases/{id}/review   ← only path to a final status
        │
Orchestration (app/runtimes/)
  ├─ base.py               InvestigationRuntime + InvestigationResult
  ├─ langgraph_runtime.py  typed state, SqliteSaver, interrupt_before=[human_review]
  └─ adk_runtime.py        SequentialAgent coordinator + BaseAgent specialists
                           + HumanApprovalGate (FunctionTool over allowlist)
        │
Shared agent logic (app/agents/) — framework-agnostic, used by BOTH runtimes
  intake_agent | evidence_agent | risk_agent | policy_agent | reporting | pipeline
        │
GenAI + RAG + Tools
  app/genai/   llm.py (mock default | live), intake.py (validate→retry→fallback),
               sanitize.py (untrusted delimiters + injection detection)
  app/rag/     policies/*.md (versioned, chunk_id-annotated),
               index.py (TF-IDF), retriever.py (citations | abstain)
  app/tools/   registry.py allowlist → transaction/device/location/history/policy
        │
Core (app/core/)
  models.py contracts | config.py env | security.py JWT+bcrypt
  db.py SQLite (users, cases, audit_events) | audit.py sha256 hash chain
  gate.py finalize_case() — human gate, self-defending
```

## 8-step workflow (README section 7)

1. Customer submits complaint → `POST /cases` (validated, own customer_id only).
2. FastAPI validates + persists (`status=intake`, audit `case_created`).
3. `POST /cases/{id}/investigate?runtime=…` (analyst) runs `run_investigation`
   or the selected runtime: GenAI intake → `ExtractedFacts` (schema-validated;
   invalid → retry once → fallback flags).
4. Runtime invokes allowlisted read-only tools; unavailable → structured
   `EvidenceItem(status=unavailable)` carried as missing evidence.
5. Risk agent derives indicators + contradictions (no verdict); policy RAG
   attaches cited passages or abstains.
6. Reporting produces `Recommendation` (priority, allowed route,
   `human_review_required=True`, evidence IDs, citations).
7. Case → `pending_human_review` (LangGraph pauses via interrupt; ADK stops
   at HumanApprovalGate).
8. Analyst decides via `POST /cases/{id}/review`; every action writes
   hash-chained audit events.

## Human gate enforcement

- `finalize_case()` in `app/core/gate.py` is the only function that can move
  a case to a final status. It requires `pending_human_review` + non-empty
  rationale, writes `review_submitted` + `case_finalized` events.
- It inspects its call stack and raises `GateBypassAttempt` from
  `app.runtimes`/`app.agents`; a test also proves no module in those
  packages imports it.
- LangGraph interrupts before `human_review`; ADK's `HumanApprovalGate`
  has no finalization path. Neither runtime can close a case.

## Security model

- JWT (`PyJWT`) + bcrypt (`passlib`); roles `customer|analyst|admin`.
- Ownership: customers get 404 on other customers' cases; only analysts see
  the queue, audit trail, investigate, and review.
- Status codes: 401 unauthenticated, 403 wrong role, 404 invisible, 409
  invalid transition (double review, re-investigate), 422 validation.
- Untrusted input: complaint + retrieved policy text are delimited DATA;
  instruction-like content is flagged, never obeyed.
- Audit: append-only sha256 chain; `verify_chain()` detects tampering; the
  module exposes no update/delete.
- Secrets only via env (`JWT_SECRET`, `LLM_API_KEY`, `DATABASE_URL`);
  `LLM_MODE=mock` default keeps tests offline and deterministic.

## Persistence

SQLite via SQLAlchemy — `users`, `cases` (+`result_json`),
`audit_events` (hash-chained), LangGraph checkpoints in
`data/checkpoints.db`. `.db` files are git-ignored.
