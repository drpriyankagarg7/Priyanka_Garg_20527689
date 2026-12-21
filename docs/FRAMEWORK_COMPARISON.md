# Framework Comparison — LangGraph vs Google ADK

Both implement `InvestigationRuntime` (`app/runtimes/base.py`) and return an
identical `InvestigationResult`. All business logic lives in shared
`app/agents/` modules — differences below are orchestration, not logic.
Parity is enforced by `tests/parity/test_parity.py`.

| Aspect | LangGraph (`langgraph_runtime.py`) | Google ADK (`adk_runtime.py`) |
|---|---|---|
| Composition | `StateGraph` — explicit typed `InvestigationState`, nodes, edges | `SequentialAgent` coordinator delegating to `BaseAgent` specialists |
| State passing | TypedDict merged across nodes | ADK session `state_delta` via `EventActions` |
| Tool use | Nodes call `app/agents` → registry | `EvidenceSpecialist` invokes allowlisted tools through real `FunctionTool`/`ToolContext` |
| Human gate | `interrupt_before=["human_review"]` — graph pauses, never resumes | `HumanApprovalGate` agent sets `pending_human_review`; no finalize path |
| Persistence | `SqliteSaver` checkpoint per `thread_id=case_id` — resumable/inspectable | `InMemorySessionService` (dev); pluggable `DatabaseSessionService` in prod |
| Outage/abstain | Conditional edges `handle_outage`/`handle_abstain` (visible in `graph.mmd`) | State flags carried by specialists (`outage`, `abstained`) |
| Introspection | `get_state()` snapshot; `draw_mermaid()` → committed `graph.mmd` | Runner events + session state inspection |
| Fit | Explicit graphs, checkpoints, interrupts — strong for auditable state machines | Agent/tool composition model — natural for coordinator + specialist LLM systems |

## Observed parity

All 4 fixtures produce identical priority, route, contradictions,
indicators, evidence IDs, policy status/citations and missing evidence
under both runtimes (see `tests/parity/`).

## Trade-offs in this codebase

- **LangGraph** gave the cleaner governance story: the pause is a property
  of the compiled graph, and checkpoints are durable + inspectable.
- **ADK** gave cleaner role decomposition (coordinator + specialists) and
  first-class tool abstractions, but required care to keep deterministic
  `BaseAgent`s offline-friendly (no LLM needed in mock mode).
- Both are equally incapable of finalizing a case — the human gate lives
  in `app/core/gate.py` and rejects runtime callers regardless.
