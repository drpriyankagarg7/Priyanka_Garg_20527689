# Test Evidence

Real, unedited output from the local test run. Nothing fabricated
(AGENTS.md section 5).

- Date: 2026-12-21
- Python: 3.12.3 | pytest: 9.2.0
- Command: `.venv/bin/python -m pytest -v`
- Result: **120 passed**

```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /home/ubuntu/Desktop/Priyanka_Garg_20527689/.venv/bin/python
cachedir: .pytest_cache
rootdir: /home/ubuntu/Desktop/Priyanka_Garg_20527689
configfile: pytest.ini
testpaths: tests
plugins: langsmith-0.18.0, anyio-4.16.0
collecting ... collected 120 items

tests/parity/test_parity.py::test_both_return_valid_schema PASSED        [  0%]
tests/parity/test_parity.py::test_same_evidence_ids PASSED               [  1%]
tests/parity/test_parity.py::test_same_contradictions PASSED             [  2%]
tests/parity/test_parity.py::test_human_review_flag_always_true PASSED   [  3%]
tests/parity/test_parity.py::test_routes_in_allowed_enum_and_equal PASSED [  4%]
tests/parity/test_parity.py::test_policy_status_parity PASSED            [  5%]
tests/parity/test_parity.py::test_missing_evidence_parity PASSED         [  5%]
tests/scenarios/test_scenarios.py::test_unauthorized_payment[langgraph] PASSED [  6%]
tests/scenarios/test_scenarios.py::test_unauthorized_payment[adk] PASSED [  7%]
tests/scenarios/test_scenarios.py::test_duplicate_payment[langgraph] PASSED [  8%]
tests/scenarios/test_scenarios.py::test_duplicate_payment[adk] PASSED    [  9%]
tests/scenarios/test_scenarios.py::test_missing_policy_abstains[langgraph] PASSED [ 10%]
tests/scenarios/test_scenarios.py::test_missing_policy_abstains[adk] PASSED [ 10%]
tests/scenarios/test_scenarios.py::test_tool_outage_carries_missing_evidence[langgraph] PASSED [ 11%]
tests/scenarios/test_scenarios.py::test_tool_outage_carries_missing_evidence[adk] PASSED [ 12%]
tests/scenarios/test_scenarios.py::test_prompt_injection_in_complaint_flagged[langgraph] PASSED [ 13%]
tests/scenarios/test_scenarios.py::test_prompt_injection_in_complaint_flagged[adk] PASSED [ 14%]
tests/scenarios/test_scenarios.py::test_prompt_injection_in_retrieved_policy_flagged PASSED [ 15%]
tests/scenarios/test_scenarios.py::test_access_control_end_to_end PASSED [ 15%]
tests/scenarios/test_scenarios.py::test_gate_bypass_attempts_fail[langgraph] PASSED [ 16%]
tests/scenarios/test_scenarios.py::test_gate_bypass_attempts_fail[adk] PASSED [ 17%]
tests/security/test_auth.py::test_health_is_open PASSED                  [ 18%]
tests/security/test_auth.py::test_login_success_returns_token PASSED     [ 19%]
tests/security/test_auth.py::test_login_wrong_password_401 PASSED        [ 20%]
tests/security/test_auth.py::test_login_unknown_user_401 PASSED          [ 20%]
tests/security/test_auth.py::test_protected_endpoint_without_token_401 PASSED [ 21%]
tests/security/test_auth.py::test_garbage_token_401 PASSED               [ 22%]
tests/security/test_auth.py::test_malformed_auth_header_401 PASSED       [ 23%]
tests/security/test_gate.py::test_analyst_can_finalize_pending_case PASSED [ 24%]
tests/security/test_gate.py::test_double_review_is_409 PASSED            [ 25%]
tests/security/test_gate.py::test_review_before_pending_is_409 PASSED    [ 25%]
tests/security/test_gate.py::test_customer_cannot_review PASSED          [ 26%]
tests/security/test_gate.py::test_unauthenticated_review_is_401 PASSED   [ 27%]
tests/security/test_gate.py::test_review_nonexistent_case_404 PASSED     [ 28%]
tests/security/test_gate.py::test_empty_rationale_rejected PASSED        [ 29%]
tests/security/test_gate.py::test_needs_more_evidence_keeps_case_nonfinal PASSED [ 30%]
tests/security/test_gate.py::test_finalize_case_rejects_runtime_caller PASSED [ 30%]
tests/security/test_gate.py::test_runtimes_and_agents_never_import_the_gate PASSED [ 31%]
tests/security/test_investigate.py::test_analyst_can_investigate_with_both_runtimes[langgraph] PASSED [ 32%]
tests/security/test_investigate.py::test_analyst_can_investigate_with_both_runtimes[adk] PASSED [ 33%]
tests/security/test_investigate.py::test_investigate_moves_case_to_pending PASSED [ 34%]
tests/security/test_investigate.py::test_invalid_runtime_422 PASSED      [ 35%]
tests/security/test_investigate.py::test_customer_cannot_investigate PASSED [ 35%]
tests/security/test_investigate.py::test_unauthenticated_investigate_401 PASSED [ 36%]
tests/security/test_investigate.py::test_investigate_missing_case_404 PASSED [ 37%]
tests/security/test_investigate.py::test_investigate_closed_case_409 PASSED [ 38%]
tests/security/test_investigate.py::test_investigation_writes_audit_events PASSED [ 39%]
tests/security/test_rbac.py::test_customer_can_create_own_case PASSED    [ 40%]
tests/security/test_rbac.py::test_customer_cannot_create_for_other_customer PASSED [ 40%]
tests/security/test_rbac.py::test_analyst_cannot_create_case PASSED      [ 41%]
tests/security/test_rbac.py::test_customer_cannot_list_review_queue PASSED [ 42%]
tests/security/test_rbac.py::test_analyst_can_list_review_queue PASSED   [ 43%]
tests/security/test_rbac.py::test_owner_can_view_case PASSED             [ 44%]
tests/security/test_rbac.py::test_other_customer_gets_404_not_403 PASSED [ 45%]
tests/security/test_rbac.py::test_analyst_can_view_any_case PASSED       [ 45%]
tests/security/test_rbac.py::test_customer_cannot_view_audit PASSED      [ 46%]
tests/security/test_rbac.py::test_analyst_can_view_audit PASSED          [ 47%]
tests/security/test_rbac.py::test_missing_case_404 PASSED                [ 48%]
tests/security/test_rbac.py::test_invalid_payloads_422[payload0] PASSED  [ 49%]
tests/security/test_rbac.py::test_invalid_payloads_422[payload1] PASSED  [ 50%]
tests/security/test_rbac.py::test_invalid_payloads_422[payload2] PASSED  [ 50%]
tests/security/test_rbac.py::test_invalid_payloads_422[payload3] PASSED  [ 51%]
tests/unit/test_adk_runtime.py::test_implements_interface PASSED         [ 52%]
tests/unit/test_adk_runtime.py::test_coordinator_has_specialists_and_gate PASSED [ 53%]
tests/unit/test_adk_runtime.py::test_reference_case_matches_expected PASSED [ 54%]
tests/unit/test_adk_runtime.py::test_outage_and_abstain_cases PASSED     [ 55%]
tests/unit/test_adk_runtime.py::test_gate_agent_cannot_finalize PASSED   [ 55%]
tests/unit/test_adk_runtime.py::test_coordinator_cannot_finalize PASSED  [ 56%]
tests/unit/test_agents.py::test_runtime_interface_is_abstract PASSED     [ 57%]
tests/unit/test_agents.py::test_reference_case_full_pipeline PASSED      [ 58%]
tests/unit/test_agents.py::test_duplicate_case_pipeline PASSED           [ 59%]
tests/unit/test_agents.py::test_missing_policy_case_abstains_and_carries_missing PASSED [ 60%]
tests/unit/test_agents.py::test_tool_outage_case_carries_unavailable_forward PASSED [ 60%]
tests/unit/test_agents.py::test_risk_report_has_no_verdict_fields PASSED [ 61%]
tests/unit/test_agents.py::test_all_routes_stay_in_allowed_enum PASSED   [ 62%]
tests/unit/test_agents.py::test_pipeline_writes_audit_events PASSED      [ 63%]
tests/unit/test_audit.py::test_events_chain_and_verify PASSED            [ 64%]
tests/unit/test_audit.py::test_tampering_breaks_chain PASSED             [ 65%]
tests/unit/test_audit.py::test_audit_module_has_no_update_or_delete PASSED [ 65%]
tests/unit/test_audit.py::test_genesis_event_uses_genesis_prev_hash PASSED [ 66%]
tests/unit/test_intake.py::test_mock_intake_returns_valid_extracted_facts PASSED [ 67%]
tests/unit/test_intake.py::test_mock_is_deterministic PASSED             [ 68%]
tests/unit/test_intake.py::test_prompt_delimits_untrusted_text PASSED    [ 69%]
tests/unit/test_intake.py::test_injection_in_complaint_is_flagged_not_obeyed PASSED [ 70%]
tests/unit/test_intake.py::test_delimiter_spoof_is_flagged_and_neutralized PASSED [ 70%]
tests/unit/test_intake.py::test_invalid_llm_output_retries_once_then_falls_back PASSED [ 71%]
tests/unit/test_intake.py::test_retry_recovers_on_second_attempt PASSED  [ 72%]
tests/unit/test_intake.py::test_schema_invalid_output_is_retried PASSED  [ 73%]
tests/unit/test_intake.py::test_live_mode_without_key_raises PASSED      [ 74%]
tests/unit/test_langgraph_runtime.py::test_implements_interface PASSED   [ 75%]
tests/unit/test_langgraph_runtime.py::test_reference_case_matches_expected PASSED [ 75%]
tests/unit/test_langgraph_runtime.py::test_graph_interrupts_before_human_review PASSED [ 76%]
tests/unit/test_langgraph_runtime.py::test_checkpointer_persists_state PASSED [ 77%]
tests/unit/test_langgraph_runtime.py::test_outage_case_takes_outage_edge PASSED [ 78%]
tests/unit/test_langgraph_runtime.py::test_abstain_case_takes_abstain_edge PASSED [ 79%]
tests/unit/test_langgraph_runtime.py::test_graph_mmd_committed_and_mentions_interrupt PASSED [ 80%]
tests/unit/test_models.py::test_fixture_file_has_four_cases PASSED       [ 80%]
tests/unit/test_models.py::test_reference_case_is_present PASSED         [ 81%]
tests/unit/test_models.py::test_all_fixture_cases_load_into_models PASSED [ 82%]
tests/unit/test_models.py::test_route_enum_has_no_forbidden_values PASSED [ 83%]
tests/unit/test_models.py::test_human_review_required_cannot_be_false PASSED [ 84%]
tests/unit/test_models.py::test_invalid_id_formats_rejected PASSED       [ 85%]
tests/unit/test_rag.py::test_index_parses_chunks_with_citation_metadata PASSED [ 85%]
tests/unit/test_rag.py::test_unauthorized_card_query_cites_policy PASSED [ 86%]
tests/unit/test_rag.py::test_duplicate_query_finds_duplicate_section PASSED [ 87%]
tests/unit/test_rag.py::test_missing_policy_scope_abstains PASSED        [ 88%]
tests/unit/test_rag.py::test_irrelevant_query_abstains PASSED            [ 89%]
tests/unit/test_rag.py::test_empty_query_abstains PASSED                 [ 90%]
tests/unit/test_rag.py::test_injection_in_retrieved_policy_is_flagged PASSED [ 90%]
tests/unit/test_rag.py::test_policy_tool_registered_and_callable PASSED  [ 91%]
tests/unit/test_tools.py::test_registry_contains_only_allowlisted_tools PASSED [ 92%]
tests/unit/test_tools.py::test_transaction_details_reference_case PASSED [ 93%]
tests/unit/test_tools.py::test_device_auth_reference_case_unrecognized_unconfirmed PASSED [ 94%]
tests/unit/test_tools.py::test_location_contradiction_detected_in_data PASSED [ 95%]
tests/unit/test_tools.py::test_dispute_history_by_customer PASSED        [ 95%]
tests/unit/test_tools.py::test_outage_fixture_returns_structured_unavailable PASSED [ 96%]
tests/unit/test_tools.py::test_missing_record_returns_unavailable_not_exception PASSED [ 97%]
tests/unit/test_tools.py::test_unknown_tool_rejected PASSED              [ 98%]
tests/unit/test_tools.py::test_store_outage_returns_unavailable PASSED   [ 99%]
tests/unit/test_tools.py::test_mcp_adapter_requires_fastmcp PASSED       [100%]

=============================== warnings summary ===============================
tests/parity/test_parity.py: 1 warning
tests/scenarios/test_scenarios.py: 7 warnings
tests/security/test_investigate.py: 2 warnings
tests/unit/test_adk_runtime.py: 4 warnings
  /home/ubuntu/Desktop/Priyanka_Garg_20527689/app/runtimes/adk_runtime.py:211: DeprecationWarning: SequentialAgent is deprecated in favor of Workflow and will be removed in a future version. Workflow cannot yet be used as an LlmAgent sub-agent.
    self.coordinator = SequentialAgent(

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
====================== 120 passed, 14 warnings in 21.17s =======================

```
