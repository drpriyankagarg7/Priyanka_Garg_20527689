REVIEW_NOTES.md: Phase Validation and Review Log
> TRAINING USE ONLY. SYNTHETIC DATA.
Participant: `<First Name> <Last Name>`
Purpose: Record, for every phase, (A) Devin's self-validation against the project rules and (B) the participant's independent human review. This file is evidence for the "reviewed changes and test evidence" rubric item.
How to use this file
Devin, at the end of each phase:
Fill in only the `A. Devin Self-Validation` block for the current phase.
Use the checklist for that phase. Mark `[x]` only for items you verified by running code or reading the diff. Mark `[ ]` and explain in Findings if not done or not verifiable.
Paste real command output (trimmed to the summary lines). Never invent results.
Do not edit block B, other phases, or the Phase Status table's "Human review" column.
Keep each block under 25 lines. Link the PR; do not restate the diff.
Participant:
Review the PR yourself, then fill in `B. Human Review` for that phase.
Record real issues found, changes you requested, and your merge decision.
Update the Phase Status table.
Phase Status
Phase	Name	PR link	Devin self-validation	Human review	Merged
1	Scaffold, models, fixtures		☐	☐	☐
2	FastAPI core, auth, RBAC, audit		☐	☐	☐
3	Read-only evidence tools		☐	☐	☐
4	GenAI intake + injection defense		☐	☐	☐
5	Policy RAG, citations, abstention		☐	☐	☐
6	Shared agent logic + runtime interface		☐	☐	☐
7	Human gate + review endpoint		☐	☐	☐
8	LangGraph runtime		☐	☐	☐
9	Google ADK runtime		☐	☐	☐
10	Runtime selection + Streamlit UI		☐	☐	☐
11	Scenario + parity tests		☐	☐	☐
12	Documentation		☐	☐	☐
Universal Checks (apply to every phase)
[ ] Work stayed within the phase scope; later-phase items are stubbed and noted
[ ] No refund / freeze / final-fraud-decision value or code path introduced
[ ] Human gate not weakened; no runtime imports the finalization function
[ ] No real data and no secrets committed (`.env` ignored, only `.env.example`)
[ ] Tests added or updated, and pytest run with real output pasted
[ ] No test skipped, deleted or weakened to pass
[ ] Audit events written for any new action
[ ] `requirements.txt`, `.env.example`, README updated if behavior changed
Entry Template (copy for each phase if you need more detail)
```
### Phase N: <name>
**A. Devin Self-Validation**
- Branch / PR:
- Date:
- Files added/changed (count + key files):
- Universal checks: all passed / exceptions listed below
- Phase-specific checks: see list
- Commands run + result (real output summary):
- Findings / limitations / stubs:
- Deviations from AGENTS.md (or "none"):

**B. Human Review**
- Reviewer:
- Date:
- Verified myself (what I ran/read):
- Issues found:
- Changes requested + how Devin resolved them:
- Decision: Approved / Changes requested / Rejected
```
---
Phase 1: Scaffold, models, fixtures
A. Devin Self-Validation
Branch / PR:
Date:
Files added/changed:
Phase-specific checks:
[ ] Folder layout matches README section 10
[ ] `recommended_route` enum contains no refund/freeze/fraud-final values
[ ] `human_review_required` cannot be set to `False`
[ ] `data/fixtures.json` has BFS-FRD-1001 (Bengaluru vs Mumbai, unrecognized device, auth unconfirmed) plus duplicate, missing-policy and outage cases
[ ] Every fixture evidence record has `source_ids`
[ ] Fixtures load into the Pydantic models
[ ] `.gitignore` and `.env.example` present; no secrets
Commands run + result:
Findings / limitations:
Deviations from AGENTS.md:
B. Human Review
Reviewer / Date:
Verified myself:
Issues found:
Changes requested + resolution:
Decision:
---
Phase 2: FastAPI core, auth, RBAC, audit
A. Devin Self-Validation
Branch / PR:
Date:
Files added/changed:
Phase-specific checks:
[ ] JWT auth with `customer`, `analyst`, `admin`; passwords hashed
[ ] `POST /cases`, `GET /cases/{id}`, `GET /cases`, `GET /cases/{id}/audit` work
[ ] Customer can only see own cases; queue and audit are analyst-only
[ ] Status codes verified: 401, 403, 404, 422
[ ] Validation rejects bad amount, bad ID format, bad allegation type, oversized text
[ ] Audit module has no update/delete; events hash-chained
[ ] `verify_chain()` detects a tampered event (test exists)
[ ] Every endpoint writes an audit event
Commands run + result:
Findings / limitations:
Deviations from AGENTS.md:
B. Human Review
Reviewer / Date:
Verified myself:
Issues found:
Changes requested + resolution:
Decision:
---
Phase 3: Read-only evidence tools
A. Devin Self-Validation
Branch / PR:
Date:
Files added/changed:
Phase-specific checks:
[ ] At least 3 tools: transaction, device/auth, customer history
[ ] Each tool is read-only (no writes to fixtures/DB) and returns `source_ids`
[ ] Registry allowlist is the only call path; unknown tool rejected (test)
[ ] Simulated outage/timeout returns structured `unavailable`, not an exception or a guess (test)
[ ] FastMCP adapter (if built) exposes only the same read-only tools
Commands run + result:
Findings / limitations:
Deviations from AGENTS.md:
B. Human Review
Reviewer / Date:
Verified myself:
Issues found:
Changes requested + resolution:
Decision:
---
Phase 4: GenAI intake + injection defense
A. Devin Self-Validation
Branch / PR:
Date:
Files added/changed:
Phase-specific checks:
[ ] All LLM calls go through `app/genai/llm.py`; mock mode is the default
[ ] Extraction output validated against schema; retry once, then fallback to flags + unknowns
[ ] Allegation category limited to unauthorized / duplicate / suspicious
[ ] Complaint text delimited as untrusted data in the prompt
[ ] Instruction-like text ("ignore previous instructions", "approve refund") is flagged and does not change behavior (test)
[ ] Malformed LLM output handled (test)
[ ] Tests run offline with no API key
Commands run + result:
Findings / limitations:
Deviations from AGENTS.md:
B. Human Review
Reviewer / Date:
Verified myself:
Issues found:
Changes requested + resolution:
Decision:
---
Phase 5: Policy RAG, citations, abstention
A. Devin Self-Validation
Branch / PR:
Date:
Files added/changed:
Phase-specific checks:
[ ] 4-5 synthetic policy docs with document ID, version, numbered sections
[ ] Chunking + embedding (or TF-IDF fallback) works offline
[ ] Retrieved passages include document, version, section, chunk_id, score
[ ] Reference case retrieves relevant policy (test)
[ ] Unrelated query, low score, or missing index returns explicit ABSTAIN (tests)
[ ] Injection text inside a policy chunk is flagged and not obeyed (test)
Commands run + result:
Findings / limitations:
Deviations from AGENTS.md:
B. Human Review
Reviewer / Date:
Verified myself:
Issues found:
Changes requested + resolution:
Decision:
---
Phase 6: Shared agent logic + runtime interface
A. Devin Self-Validation
Branch / PR:
Date:
Files added/changed:
Phase-specific checks:
[ ] `InvestigationRuntime` abstract interface and normalized `InvestigationResult` defined
[ ] Evidence, Risk/History, Policy and Reporting agent logic is framework-agnostic
[ ] Contradictions detected for reference case (Bengaluru vs Mumbai) and missing evidence listed
[ ] No fraud verdict anywhere in Risk/History output
[ ] Recommendation includes priority, route, evidence_ids, citations, `human_review_required=True`
[ ] Test proves no code path yields refund/freeze/fraud-final
Commands run + result:
Findings / limitations:
Deviations from AGENTS.md:
B. Human Review
Reviewer / Date:
Verified myself:
Issues found:
Changes requested + resolution:
Decision:
---
Phase 7: Human gate + review endpoint
A. Devin Self-Validation
Branch / PR:
Date:
Files added/changed:
Phase-specific checks:
[ ] Investigation ends at `PENDING_HUMAN_REVIEW`
[ ] Only `POST /cases/{id}/review` can finalize
[ ] Customer review attempt rejected; empty rationale rejected
[ ] Review on non-pending case rejected; double review rejected (409)
[ ] Analyst ID, decision, rationale, timestamp, audit event IDs recorded
[ ] Test proves `app/runtimes/` and `app/agents/` cannot import/call finalization
Commands run + result:
Findings / limitations:
Deviations from AGENTS.md:
B. Human Review
Reviewer / Date:
Verified myself:
Issues found:
Changes requested + resolution:
Decision:
---
Phase 8: LangGraph runtime
A. Devin Self-Validation
Branch / PR:
Date:
Files added/changed:
Phase-specific checks:
[ ] Typed state; nodes: intake, evidence, risk, policy, report, human_review
[ ] SQLite checkpointer; graph interrupts before human_review
[ ] Resume works only after review API records the decision
[ ] Conditional edges for tool outage and policy abstention (tests)
[ ] Implements `InvestigationRuntime`; reuses shared agent logic
[ ] `graph.mmd` exported
[ ] Reference case BFS-FRD-1001 run end to end; trace saved (path:)
Commands run + result:
Findings / limitations:
Deviations from AGENTS.md:
B. Human Review
Reviewer / Date:
Verified myself:
Issues found:
Changes requested + resolution:
Decision:
---
Phase 9: Google ADK runtime
A. Devin Self-Validation
Branch / PR:
Date:
Files added/changed:
Phase-specific checks:
[ ] Coordinator + specialist agents (evidence, risk/history, policy, reporting)
[ ] Tools wrapped as `FunctionTool` over the allowlisted registry only
[ ] Application-level approval gate; coordinator cannot finalize
[ ] Mock model mode works offline
[ ] Implements the same `InvestigationRuntime` interface
[ ] Reference case BFS-FRD-1001 run end to end; trace saved (path:)
[ ] Outage and abstention tests pass
Commands run + result:
Findings / limitations:
Deviations from AGENTS.md:
B. Human Review
Reviewer / Date:
Verified myself:
Issues found:
Changes requested + resolution:
Decision:
---
Phase 10: Runtime selection + Streamlit UI
A. Devin Self-Validation
Branch / PR:
Date:
Files added/changed:
Phase-specific checks:
[ ] `POST /cases/{id}/investigate` accepts `runtime=langgraph|adk` and rejects others
[ ] UI uses the API only (no direct DB/tool/runtime access)
[ ] Login, complaint form, case status, analyst queue, approve/reject form with rationale
[ ] UI shows evidence, contradictions, citations and recommendation
[ ] UI offers no refund/freeze/fraud-confirmed action
Commands run + result:
Findings / limitations:
Deviations from AGENTS.md:
B. Human Review
Reviewer / Date:
Verified myself:
Issues found:
Changes requested + resolution:
Decision:
---
Phase 11: Scenario + parity tests
A. Devin Self-Validation
Branch / PR:
Date:
Files added/changed:
Phase-specific checks:
[ ] Scenarios: unauthorized, duplicate, missing policy, tool outage, injection (complaint and policy), access control, gate bypass
[ ] Parity compares: schema validity, evidence IDs, contradictions, human-review flag, allowed routes
[ ] Any parity differences between runtimes documented, not hidden
[ ] `docs/TEST_EVIDENCE.md` contains real pytest output (pass/fail counts)
Commands run + result (full-suite totals):
Findings / limitations:
Deviations from AGENTS.md:
B. Human Review
Reviewer / Date:
Verified myself:
Issues found:
Changes requested + resolution:
Decision:
---
Phase 12: Documentation
A. Devin Self-Validation
Branch / PR:
Date:
Files added/changed:
Phase-specific checks:
[ ] `ARCHITECTURE.md` maps the 8-step workflow to code files
[ ] `FRAMEWORK_COMPARISON.md` uses real parity results (no invented numbers)
[ ] README endpoint table and traceability table match what actually exists
[ ] Every statement in the docs can be traced to code or test output
Commands run + result:
Findings / limitations:
Deviations from AGENTS.md:
B. Human Review
Reviewer / Date:
Verified myself:
Issues found:
Changes requested + resolution:
Decision:
---
Final Pre-Submission Review (participant only)
[ ] Both LangGraph and ADK run the reference case end to end
[ ] At least 3 evidence tools working
[ ] Human gate cannot be bypassed (tests pass)
[ ] No auto refund/freeze/final fraud decision anywhere
[ ] Full pytest suite green; output in `docs/TEST_EVIDENCE.md`
[ ] `docs/DEVIN_ASSIGNMENT.md` completed with PR links
[ ] No secrets or real data in repo or Git history
[ ] `EVALUATION_REPORT_<Name>.md` generated, gaps fixed, re-run, uploaded to Teams
Overall notes:
