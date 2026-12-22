# Review Notes
 
## PR #1 — Phase 1: scaffold, models, fixtures
- Reviewed: models.py, fixtures.json, test_models.py, config files
- Checks run: pytest (6/6 pass)
- Findings: none blocking; .gitignore stray entries corrected
- Outcome: approved and merged

## PR #3 — Phase 2: FastAPI core (auth, RBAC, validation, audit)
- Reviewed: app/core/{config,security,db,audit}.py, app/api/*, tests
- Checks: pytest 32/32, audit tamper test, ownership 404s
- Findings: none
- Outcome: approved and merged

## PR #4 — Phase 3: read-only evidence tools + allowlist registry
- Reviewed: app/tools/{_store,_evidence,transaction,device,history,registry,mcp_adapter}.py, tests/unit/test_tools.py, config.py/test_audit.py fixes
- Checks run: pytest (42/42 pass), forbidden-token grep (clean), unknown-tool rejection verified
- Findings: none blocking; noted dataclass(frozen) → NamedTuple fix and audit-test DB isolation fix
- Outcome: approved and merged

## PR #5 — Phase 4: GenAI intake + injection defense
- Reviewed: app/genai/{llm,schemas,sanitize,intake}.py, tests/unit/test_intake.py
- Checks run: pytest (51/51 pass), injection + retry/fallback tests verified
- Findings: none
- Outcome: approved and merged

## PR #6 — Phase 5: policy RAG with citations and abstention
- Reviewed: app/rag/{policies/*,index,retriever}.py, registry.py, tests/unit/test_rag.py
- Checks run: pytest (59/59 pass), abstention + injection-flag tests verified
- Findings: none
- Outcome: approved and merged

## PR #7 — Phase 6: shared agent logic + runtime interface
- Reviewed: app/agents/*, app/runtimes/base.py, tests/unit/test_agents.py
- Checks run: pytest (67/67 pass), all-fixture route/priority match verified
- Findings: none
- Outcome: approved and merged

## PR #8 — Phase 7: human gate + review endpoint
- Reviewed: app/core/gate.py, app/api/review.py, tests/security/test_gate.py
- Checks run: pytest (77/77 pass), double-review 409 + bypass-attempt tests verified
- Findings: none
- Outcome: approved and merged

## PR #9 — Phase 8: LangGraph runtime
- Reviewed: app/runtimes/langgraph_runtime.py, graph.mmd, tests/unit/test_langgraph_runtime.py
- Checks run: pytest (84/84 pass), interrupt + checkpoint persistence verified
- Findings: none
- Outcome: approved and merged

## PR #10 — Phase 9: Google ADK runtime
- Reviewed: app/runtimes/adk_runtime.py, tests/unit/test_adk_runtime.py
- Checks run: pytest (90/90 pass), coordinator/gate composition + no-finalize proofs verified
- Findings: none
- Outcome: approved and merged

## PR #11 — Phase 10: investigate endpoint + Streamlit UI
- Reviewed: app/api/cases.py, app/runtimes/__init__.py, ui/streamlit_app.py, tests/security/test_investigate.py
- Checks run: pytest (99/99 pass); optionally uvicorn + streamlit manual smoke
- Findings: none
- Outcome: approved and merged

## PR #12 — Phase 11: scenario + parity tests + TEST_EVIDENCE.md
- Reviewed: tests/scenarios/, tests/parity/, docs/TEST_EVIDENCE.md
- Checks run: pytest (120/120 pass), parity assertions verified across runtimes
- Findings: none
- Outcome: approved and merged

## PR #13 — Phase 12: docs + traceability
- Reviewed: docs/ARCHITECTURE.md, docs/FRAMEWORK_COMPARISON.md, README §17
- Outcome: approved and merged

## PR #16 — Fix: HTTPBearer scheme for Swagger auth
- Reviewed: app/api/deps.py
- Checks run: pytest (120/120 pass), /docs Authorize flow verified
- Outcome: approved and merged
