FinTrust Bank: AI-Powered Banking Fraud Investigation and Dispute Resolution
> **TRAINING USE ONLY. SYNTHETIC DATA.** FinTrust Bank is fictional. All customers, transactions, devices, policies and cases in this repository are fabricated for training. No real customer data or real secrets may be committed.
Participant: `<First Name> <Last Name>`
Programme: Unified BFS Capstone (GenAI + Agentic AI + Devin AI)
Repository status: `In progress` (update as phases complete)
---
1. Problem Statement
FinTrust Bank receives card-payment and digital-transfer disputes. Investigators must reconcile each complaint against transaction details, device signals, customer history and banking policies. Manual review is slow and the evidence is fragmented across systems.
This project builds one explainable, AI-assisted investigation system that:
organizes the evidence,
grounds recommendations in versioned policy passages with citations,
recommends a review route and priority, and
requires an authorized human analyst to make every consequential decision.
2. Business Objectives
#	Objective	How this project addresses it
1	Accelerate complaint intake, evidence gathering and analyst preparation using GenAI	GenAI intake extracts structured facts; agents gather evidence automatically
2	Improve consistency with policy-grounded recommendations, citations and audit logs	Policy RAG with document/version/section/chunk citations; hash-chained audit log
3	Compare LangGraph and Google ADK on the same cases	Two runtimes behind one interface, plus parity tests on shared fixtures
4	Use Devin AI to build, test and maintain the supporting banking API in a controlled workflow	One branch and PR per phase, human-reviewed, documented in `docs/DEVIN_ASSIGNMENT.md`
5	Keep the system secure and human-governed	No automatic refunds, freezes or final fraud decisions; enforced human gate
3. Non-Negotiable Governance Rules
The system never issues refunds, freezes accounts, or makes a final fraud decision.
It only produces a recommendation (review priority and recommended route) with evidence IDs and policy citations.
The human decision gate is technically enforced in code and cannot be bypassed by any runtime.
Evidence tools are read-only and accessed only through an allowlisted registry.
When evidence or policy is missing, the system abstains explicitly and never guesses.
Every action writes an append-only, hash-chained audit event.
Complaint text and retrieved policy text are untrusted input (prompt-injection defense).
Devin AI is a development assistant only; it is never part of the runtime decision path.
4. Synthetic Reference Case
Field	Value
Case ID	`BFS-FRD-1001`
Customer ID	`CUST-1024`
Transaction ID	`TXN-98765`
Disputed transaction	₹45,000 online card payment
Customer-reported location	Bengaluru
Transaction-associated location	Mumbai
Device	Unrecognized
Authentication evidence	Not yet confirmed
Additional fixtures in `data/fixtures.json` cover a duplicate payment, an unauthorized payment with missing policy, and a tool-outage scenario.
5. Input Parameters
Case ID, customer ID, transaction ID
Complaint text and allegation type (`unauthorized`, `duplicate`, `suspicious`)
Transaction amount, currency, channel, merchant/beneficiary, timestamp, status
Customer-reported and transaction-associated locations
Device recognition, login/authentication evidence, event timestamps
Prior dispute history and verified customer confirmations
Applicable policy document, version and source reference; reviewer identity/status
6. Architecture
```
┌──────────────────────────────────────────────────────────────┐
│ 1. Presentation Layer     Streamlit UI (ui/streamlit_app.py) │
└───────────────────────────────┬──────────────────────────────┘
                                │ HTTPS/JSON (API only)
┌───────────────────────────────▼──────────────────────────────┐
│ 2. Microservice Layer     FastAPI: validation, JWT auth,     │
│                           RBAC, case persistence, audit views│
└───────┬───────────────────────┬───────────────────────┬──────┘
        │                       │                       │
┌───────▼────────┐   ┌──────────▼───────────┐   ┌───────▼──────────┐
│ 3. GenAI       │   │ 4. Orchestration     │   │ 6. Review, Audit │
│ Knowledge      │   │ InvestigationRuntime │   │ & Engineering    │
│ - Intake (JSON │   │  ├─ LangGraph        │   │ - Human gate     │
│   schema)      │   │  │  (state,          │   │ - Append-only    │
│ - Embeddings   │   │  │  checkpoints,     │   │   audit chain    │
│ - Policy RAG   │   │  │  interrupt)       │   │ - Devin AI       │
│ - Abstention   │   │  └─ Google ADK       │   │   (dev-time only)│
│ - Injection    │   │     (coordinator +   │   └──────────────────┘
│   defense      │   │     specialists +    │
└────────────────┘   │     approval gate)   │
                     └──────────┬───────────┘
                                │ allowlisted calls only
                     ┌──────────▼───────────┐
                     │ 5. Agent & Evidence  │
                     │ Layer: read-only     │
                     │ tools (+ optional    │
                     │ FastMCP adapter)     │
                     └──────────────────────┘
```
LangGraph and Google ADK are alternative implementations behind the same `InvestigationRuntime` interface. They are not required to call one another. Both reuse the same shared agent logic in `app/agents/`, so differences in results reflect the framework, not duplicated business logic.
7. End-to-End Workflow (8 Steps)
Customer submits a complaint and reference data through the UI.
FastAPI validates the request and user access, then creates the case record.
GenAI extracts complaint facts and unknowns into a constrained JSON schema.
The selected runtime (LangGraph or Google ADK) invokes the approved transaction, device, history and policy-retrieval tools.
Specialist agents reconcile indicators and contradictions; policy RAG attaches versioned source passages.
The runtime produces a normalized recommendation and review priority with evidence IDs, without deciding fraud.
The case pauses at `PENDING_HUMAN_REVIEW`; an analyst makes and records the disposition.
The system returns status and writes traceable audit events; the same fixtures drive parity tests across runtimes.
8. Agents and Responsibilities
#	Agent	Output
1	Complaint Intake / GenAI Assistant	Allegation category, structured facts, summary, unknown fields, input-validation flags
2	Transaction and Device Evidence Agent	Transaction details, device recognition, authentication evidence status, source IDs
3	Risk Indicator / Customer History Agent	Observed indicators, disputed history, contradictions, missing evidence. No fraud verdict
4	Banking Policy Retrieval Agent	Policy passages with document/version/section/chunk references, or explicit abstention
5	Reporting and Recommendation Agent	Normalized case report, evidence-backed review priority, recommended route, human-review flag (always true)
6	Human Review and Compliance Control	Analyst identity, approval/rejection rationale, final routing, timestamp, audit event IDs
9. Technology Stack
Area	Technology
Language / API	Python 3.x, FastAPI, Pydantic, Uvicorn
UI	Streamlit
Persistence	SQLite (cases, checkpoints, audit chain)
Auth	JWT, role-based access (`customer`, `analyst`, `admin`), hashed passwords
GenAI	Approved LLM via a single wrapper (with deterministic mock mode), prompt engineering, JSON-schema validation
RAG	Local embeddings (TF-IDF fallback for offline runs), vector search, versioned synthetic policy docs
Orchestration	LangGraph and Google Agent Development Kit (alternative implementations)
Tool connectivity	Approved API functions; optional FastMCP adapter
Testing	pytest, httpx
Engineering assistant	Devin AI (implementation, tests, debugging, reviewable PRs)
10. Repository Layout
```
app/
  main.py                    FastAPI application entry point
  api/                       cases.py, review.py, auth.py
  core/                      config, db, security, audit, models, gate
  genai/                     llm.py, intake.py, schemas.py, sanitize.py
  rag/                       policies/*.md, index.py, retriever.py
  tools/                     transaction.py, device.py, history.py, registry.py
  agents/                    shared agent logic, reporting.py
  runtimes/                  base.py, langgraph_runtime.py, adk_runtime.py
ui/
  streamlit_app.py
data/
  fixtures.json
tests/
  unit/  security/  scenarios/  parity/
docs/
  ARCHITECTURE.md  DEVIN_ASSIGNMENT.md  REVIEW_NOTES.md
  FRAMEWORK_COMPARISON.md  TEST_EVIDENCE.md
AGENTS.md
Case_Study_Evaluator_Prompt.md
graph.mmd
requirements.txt  pytest.ini  .env.example  .gitignore
```
11. Setup
```bash
# 1. Clone and enter the repo
git clone <your-repo-url>
cd <repo-folder>

# 2. Create a virtual environment
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment
cp .env.example .env             # then edit values; never commit .env
```
Key environment variables (see `.env.example`):
Variable	Purpose
`LLM_MODE`	`mock` (default, offline, deterministic) or `live`
`LLM_API_KEY`	Provider key, only when `LLM_MODE=live`
`JWT_SECRET`	Signing secret for tokens
`DATABASE_URL`	SQLite path
12. Running
```bash
# API
uvicorn app.main:app --reload --port 8000

# UI (separate terminal)
streamlit run ui/streamlit_app.py

# Tests
pytest -v
```
API docs are served at `http://localhost:8000/docs` when the API is running.
13. REST API Summary
Method	Endpoint	Role	Purpose
POST	`/auth/login`	any	Obtain JWT
POST	`/cases`	customer	Submit a complaint and create a case
GET	`/cases/{id}`	owner / analyst	View case status
GET	`/cases`	analyst	Human-review queue
POST	`/cases/{id}/investigate`	analyst / system	Run investigation (`runtime=langgraph|adk`)
GET	`/cases/{id}/audit`	analyst	View audit trail
POST	`/cases/{id}/review`	analyst	Record approve/reject with rationale (the only way to finalize)
> Update this table to match the implemented endpoints.
> Implemented as of Phase 2: `POST /auth/login`, `POST /cases`, `GET /cases/{id}`, `GET /cases`, `GET /cases/{id}/audit`, `GET /health`. `/cases/{id}/investigate` and `/cases/{id}/review` arrive in later phases.
14. Human Decision Gate
After investigation, the case status is `PENDING_HUMAN_REVIEW`.
Only `POST /cases/{id}/review`, called by an authenticated analyst with a non-empty rationale, can move a case to a final status.
The finalization function lives in the API/core layer. Neither runtime imports or calls it, and a test enforces this.
Each disposition records analyst ID, decision, rationale, timestamp and audit event IDs.
Allowed recommended routes are an explicit enum that excludes refund, freeze and fraud-final values.
15. Testing Strategy
Suite	Covers
`tests/unit`	Models, tools, intake schema, retriever, audit chain
`tests/security`	Auth failures, RBAC and ownership, injection, tamper detection, gate bypass
`tests/scenarios`	Unauthorized payment, duplicate payment, missing policy, tool outage, prompt injection, access control
`tests/parity`	Same fixtures through LangGraph and ADK: schema validity, evidence IDs, contradictions, human-review flag, allowed routes
Real test output is recorded in `docs/TEST_EVIDENCE.md`. Results are never fabricated.
16. Devin AI Engineering Workflow
Devin is connected to this repository through Git.
Work is split into phases; each phase is one branch and one PR.
Rules for Devin are in `AGENTS.md`.
Every PR includes tests and pytest output, and is reviewed by the participant before merge.
Documentation: `docs/DEVIN_ASSIGNMENT.md` (task definitions, scope, constraints, PR links) and `docs/REVIEW_NOTES.md` (review findings and changes requested).
Devin is used for API changes, tests, debugging and code review. It is not part of the runtime decision path.
17. Requirements-to-Evidence Traceability
Requirement	Evidence	Status
Same case end to end in LangGraph and ADK	`app/runtimes/`, traces in `docs/`, `tests/parity`	☐
At least 3 working read-only evidence tools	`app/tools/`, `tests/unit`	☐
Policy citations (doc/version/section/chunk)	`app/rag/`, tests	☐
Safe handling of unavailable information	Outage and abstention tests	☐
Explainable outputs with evidence IDs	Recommendation schema, report output	☐
Mandatory, enforced human gate	`app/core/gate.py`, `tests/security`	☐
Working REST API	`app/api/`, `/docs`	☐
Validation and security tests	`tests/`	☐
Auditable case history	`app/core/audit.py`, `GET /cases/{id}/audit`	☐
Documented Devin assignment, reviewed changes, test evidence	`docs/DEVIN_ASSIGNMENT.md`, `docs/REVIEW_NOTES.md`, `docs/TEST_EVIDENCE.md`	☐
Framework comparison	`docs/FRAMEWORK_COMPARISON.md`	☐
Tick each box only when the evidence exists in the repo.
18. Self-Evaluation
`Case_Study_Evaluator_Prompt.md` is in the repository root.
Run the prompt from `reviewprompt.txt` in Devin with the participant name filled in.
The output is saved as `EVALUATION_REPORT_<First>_<Last>.md` in the repo root.
Fix any gaps found, re-run, then upload the report to Microsoft Teams as instructed by the trainer.
19. Security Notes
Synthetic data only; no real customer data.
No secrets in Git. `.env` is git-ignored; only `.env.example` is committed.
Passwords are hashed; tokens are signed; endpoints enforce role and ownership checks.
Complaint text and retrieved policy text are treated as untrusted and delimited in prompts.
20. Limitations
Training project using fictional data and fictional policies.
Mock LLM mode is deterministic and used for tests; live-model behavior can differ.
Not intended for production banking use.
