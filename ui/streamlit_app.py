"""FinTrust dispute-investigation UI (Streamlit).

Talks ONLY to the FastAPI backend over HTTP (AGENTS.md section 3).
Start the API first: uvicorn app.main:app --port 8000
Then: streamlit run ui/streamlit_app.py
"""

from __future__ import annotations

import os

import httpx
import streamlit as st

API_BASE = os.getenv("UI_API_BASE", "http://localhost:8000")

st.set_page_config(page_title="FinTrust Dispute Investigation")
st.title("FinTrust Bank - Dispute Investigation")
st.caption("Synthetic training data only. All consequential decisions require a human analyst.")


def api(method: str, path: str, **kwargs):
    token = st.session_state.get("token")
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    resp = httpx.request(method, f"{API_BASE}{path}", headers=headers, timeout=30, **kwargs)
    return resp


def login_form():
    with st.form("login"):
        user = st.text_input("Username")
        pw = st.text_input("Password", type="password")
        if st.form_submit_button("Sign in"):
            resp = api("POST", "/auth/login", json={"username": user, "password": pw})
            if resp.status_code == 200:
                st.session_state["token"] = resp.json()["access_token"]
                st.session_state["user"] = user
                st.rerun()
            else:
                st.error("Login failed (check synthetic credentials)")


def customer_view():
    st.subheader("Submit a dispute")
    with st.form("complaint"):
        customer_id = st.text_input("Customer ID", value="CUST-1024")
        txn = st.text_input("Transaction ID", value="TXN-98765")
        category = st.selectbox("Allegation", ["unauthorized", "duplicate", "suspicious"])
        location = st.text_input("Your location", value="Bengaluru")
        text = st.text_area("Describe the issue")
        if st.form_submit_button("Submit"):
            resp = api("POST", "/cases", json={
                "customer_id": customer_id,
                "transaction_id": txn,
                "allegation_category": category,
                "customer_reported_location": location or None,
                "text": text,
            })
            if resp.status_code == 201:
                st.success(f"Case created: {resp.json()['case_id']}")
            else:
                st.error(f"{resp.status_code}: {resp.text}")

    st.subheader("Check case status")
    case_id = st.text_input("Case ID", value="BFS-FRD-")
    if st.button("Fetch") and case_id:
        resp = api("GET", f"/cases/{case_id}")
        if resp.status_code == 200:
            st.json(resp.json())
        else:
            st.error(f"{resp.status_code}: {resp.text}")


def analyst_view():
    st.subheader("Review queue")
    if st.button("Refresh queue"):
        st.session_state.pop("queue", None)
    if "queue" not in st.session_state:
        resp = api("GET", "/cases")
        st.session_state["queue"] = resp.json() if resp.status_code == 200 else []
    for row in st.session_state["queue"]:
        st.write(f"`{row['case_id']}` - {row['status']} - {row['transaction_id']}")

    case_id = st.text_input("Case ID", key="analyst_case")

    col1, col2 = st.columns(2)
    with col1:
        runtime = st.selectbox("Runtime", ["langgraph", "adk"])
        if st.button("Run investigation") and case_id:
            resp = api("POST", f"/cases/{case_id}/investigate", params={"runtime": runtime})
            if resp.status_code == 200:
                st.json(resp.json())
            else:
                st.error(f"{resp.status_code}: {resp.text}")
    with col2:
        if st.button("View audit trail") and case_id:
            resp = api("GET", f"/cases/{case_id}/audit")
            if resp.status_code == 200:
                body = resp.json()
                st.write("Chain valid:", body["chain_valid"])
                for e in body["events"]:
                    st.write(f"`{e['event_id']}` {e['action']} by {e['actor']}")
            else:
                st.error(f"{resp.status_code}: {resp.text}")

    st.subheader("Record disposition (human decision)")
    with st.form("review"):
        decision = st.selectbox("Decision", ["approved", "rejected", "needs_more_evidence"])
        route = st.selectbox(
            "Final route",
            ["", "standard_review", "priority_review",
             "escalate_to_senior_analyst", "request_more_evidence"],
        )
        rationale = st.text_area("Rationale (required)")
        if st.form_submit_button("Submit review") and case_id:
            resp = api("POST", f"/cases/{case_id}/review", json={
                "decision": decision,
                "rationale": rationale,
                "final_route": route or None,
            })
            if resp.status_code == 200:
                st.success(f"Status: {resp.json()['status']}")
            else:
                st.error(f"{resp.status_code}: {resp.text}")


if "token" not in st.session_state:
    login_form()
else:
    st.write(f"Signed in as **{st.session_state['user']}**")
    if st.button("Sign out"):
        st.session_state.clear()
        st.rerun()
    tab1, tab2 = st.tabs(["Customer", "Analyst"])
    with tab1:
        customer_view()
    with tab2:
        analyst_view()
