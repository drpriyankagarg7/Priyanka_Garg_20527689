PROJECT RULES (apply to every task)
- Synthetic data only. Reference case: BFS-FRD-1001 / CUST-1024 / TXN-98765, disputed ₹45,000
  online card payment; customer says Bengaluru, txn associated with Mumbai, device unrecognized,
  authentication evidence unconfirmed.
- The system NEVER issues refunds, freezes accounts, or makes a final fraud decision.
  It only recommends a review route + priority. A human analyst decides.
- Human gate must be technically enforced in code (not just a prompt), and not bypassable by any runtime.
- Evidence tools are read-only. Agents may only call approved tools.
- Both LangGraph and Google ADK runtimes implement the SAME interface and run the SAME case.
- If evidence or policy is missing, abstain explicitly; never guess.
- Every action writes an append-only audit event.
- No secrets in Git. LLM calls go through one client wrapper with a deterministic mock mode so tests run offline.
- Devin is a development assistant only; it is never part of the runtime decision path.
- Every task: write pytest tests, run them, include output in the PR description.
