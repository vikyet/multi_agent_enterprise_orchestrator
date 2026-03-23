"""
Aegis Streamlit UI — browse vendors/invoices, run the LangGraph audit workflow,
and approve Gatekeeper actions via HTTP (same as STOMP / WebSocket flow).

Run from agent-python:
  pip install -e ".[ui]"
  streamlit run streamlit_app/app.py
"""

from __future__ import annotations

import os
import queue
import threading
import traceback
from typing import Any

import httpx
import pandas as pd
import streamlit as st

from aegis_agent import clients
from aegis_agent.graph import build_audit_graph
from aegis_agent import java_api

# Patch nodes module-level URLs before workflow (imports cache env at first load).
import aegis_agent.nodes as audit_nodes


def _base_url() -> str:
    return st.session_state.get("java_base_url", java_api.default_base_url()).rstrip("/")


def _configure_workflow_env(base: str, invoice_mode: str) -> None:
    """Point the LangGraph nodes at the Java API and optional Tavily."""
    audit_nodes.JAVA_BASE_URL = base
    if invoice_mode == "Java API (MySQL)":
        audit_nodes.INVOICE_DATA_BASE_URL = base
    else:
        audit_nodes.INVOICE_DATA_BASE_URL = "mock"


def main() -> None:
    st.set_page_config(page_title="Aegis Orchestrator", layout="wide")
    st.title("Aegis — Enterprise AI Orchestrator")
    st.caption("Hybrid control plane (Java) + LangGraph agents (Python). Use the tabs below.")

    with st.sidebar:
        st.header("Connection")
        default = java_api.default_base_url()
        java_base = st.text_input("Java backend base URL", value=default, help="Spring Boot on :8080")
        st.session_state.java_base_url = java_base.rstrip("/")

        st.divider()
        st.markdown("**Requirements**")
        st.markdown(
            "- MySQL + `sql/schema.sql` / `data.sql`\n"
            "- Redis (Gatekeeper pending state)\n"
            "- Java: `mvn spring-boot:run`"
        )

    tab_overview, tab_data, tab_audit, tab_gate, tab_eval = st.tabs(
        ["Overview", "Data (vendors & invoices)", "Audit workflow", "Gatekeeper", "Evaluator"]
    )

    with tab_overview:
        st.markdown(
            """
### What this app does

1. **Data** — Read vendors and invoices from the Java REST API (`/api/vendors`, `/api/invoices`).
2. **Audit workflow** — Runs the LangGraph pipeline (Supervisor → Auditor → Research → optional human approval).
3. **Gatekeeper** — Sensitive writes require approval. The agent calls `POST /api/gatekeeper/execute` and blocks until you **Approve** or **Reject** here (HTTP `POST /api/gatekeeper/resolve`), same outcome as the STOMP WebSocket UI.

**Tip:** Start the workflow in a **background thread**, then open **Gatekeeper** (or use the pending table under Audit) to approve the pending `actionId`.
            """
        )

    with tab_data:
        st.subheader("Vendors & invoices")
        col1, col2 = st.columns(2)
        with col1:
            name_filter = st.text_input("Vendor name filter (optional)", "")
        with col2:
            inv_status = st.selectbox("Invoice status filter", ["", "PENDING", "FLAGGED", "APPROVED"])

        if st.button("Load data", key="load_data"):
            try:
                vendors = java_api.list_vendors(_base_url(), name_filter=name_filter or None)
                st.session_state.vendors_df = pd.DataFrame(vendors)
                invoices = java_api.list_invoices(_base_url(), status=inv_status or None)
                st.session_state.invoices_df = pd.DataFrame(invoices)
            except httpx.HTTPError as e:
                st.error(f"HTTP error: {e}")
            except Exception as e:
                st.error(str(e))

        vdf = st.session_state.get("vendors_df")
        idf = st.session_state.get("invoices_df")
        if vdf is not None and not vdf.empty:
            st.markdown("**Vendors**")
            st.dataframe(vdf, use_container_width=True)
        elif vdf is not None:
            st.info("No vendors returned.")
        if idf is not None and not idf.empty:
            st.markdown("**Invoices**")
            st.dataframe(idf, use_container_width=True)
        elif idf is not None:
            st.info("No invoices returned.")

    with tab_audit:
        st.subheader("LangGraph audit workflow")
        invoice_mode = st.radio(
            "Invoice data source",
            ["mock (demo)", "Java API (MySQL)"],
            horizontal=True,
            help="Mock uses stub invoices. Java uses GET /api/invoices (first invoice drives the demo).",
        )
        st.caption(
            "When invoice vs market price differs by >15%, the graph routes to **human_approval**, "
            "which blocks on the Gatekeeper until you resolve it in the **Gatekeeper** tab."
        )

        if "wf_queue" not in st.session_state:
            st.session_state.wf_queue = queue.Queue()

        if st.button("Run workflow in background", type="primary"):
            st.session_state.wf_queue = queue.Queue()
            st.session_state.wf_last_error = None
            base = _base_url()
            mode = "Java API (MySQL)" if invoice_mode == "Java API (MySQL)" else "mock"
            _configure_workflow_env(base, mode)
            q: queue.Queue = st.session_state.wf_queue

            def _run() -> None:
                try:
                    graph = build_audit_graph()
                    out = graph.invoke({})
                    q.put(("ok", out))
                except Exception as e:
                    q.put(("err", f"{e}\n{traceback.format_exc()}"))

            t = threading.Thread(target=_run, daemon=True)
            t.start()
            st.session_state.wf_thread = t
            st.success("Workflow started. If it waits on Gatekeeper, approve the pending action below.")

        # Pending actions for approval while workflow runs
        st.markdown("#### Pending Gatekeeper actions")
        if st.button("Refresh pending list"):
            try:
                st.session_state.pending_actions = java_api.list_pending_gatekeeper_actions(_base_url())
            except Exception as e:
                st.error(str(e))

        pending = st.session_state.get("pending_actions") or []
        if pending:
            st.dataframe(pd.DataFrame(pending), use_container_width=True)
            with st.form("resolve_pending"):
                action_id = st.text_input("actionId to resolve", value=pending[0].get("actionId", ""))
                c1, c2 = st.columns(2)
                approved = c1.radio("Decision", ["Approve", "Reject"], horizontal=True)
                reason = c2.text_input("Reason (optional)", "")
                if st.form_submit_button("Submit decision"):
                    try:
                        java_api.resolve_gatekeeper(
                            _base_url(),
                            action_id=action_id.strip(),
                            approved=(approved == "Approve"),
                            reason=reason or None,
                        )
                        st.success("Submitted. The blocked workflow should continue.")
                    except Exception as e:
                        st.error(str(e))
        else:
            st.info("No pending actions loaded. Click **Refresh pending list** after starting a workflow.")

        # Show workflow result
        st.markdown("#### Workflow result")
        q: queue.Queue = st.session_state.wf_queue
        try:
            while True:
                tag, val = q.get_nowait()
                if tag == "ok":
                    st.session_state.wf_last_result = val
                else:
                    st.session_state.wf_last_error = val
        except queue.Empty:
            pass

        if st.session_state.get("wf_last_error"):
            st.error(st.session_state.wf_last_error)
        res = st.session_state.get("wf_last_result")
        if res:
            st.json(
                {
                    "task_history": res.get("task_history"),
                    "current_discrepancies": res.get("current_discrepancies"),
                    "approval_status": res.get("approval_status"),
                }
            )

    with tab_gate:
        st.subheader("Gatekeeper (manual test)")
        st.write(
            "Submit a write action that blocks until you approve. "
            "Use **Approve** after the request appears in pending (or run two browser sessions)."
        )
        inv_id = st.number_input("Invoice ID", min_value=1, value=1, step=1)
        new_status = st.selectbox("Target status", ["PENDING", "FLAGGED", "APPROVED"])
        if "gk_queue" not in st.session_state:
            st.session_state.gk_queue = queue.Queue()

        if st.button("Submit UPDATE_INVOICE_STATUS (background — then Approve below)", key="gk_block"):
            st.session_state.gk_queue = queue.Queue()
            gkq: queue.Queue = st.session_state.gk_queue
            base = _base_url()
            payload = {"invoiceId": int(inv_id), "status": new_status}

            def _gk() -> None:
                try:
                    out = java_api.submit_gatekeeper_execute(
                        base,
                        action_type="UPDATE_INVOICE_STATUS",
                        payload=payload,
                    )
                    gkq.put(("ok", out))
                except Exception as e:
                    gkq.put(("err", str(e)))

            threading.Thread(target=_gk, daemon=True).start()
            st.info("Request sent. Refresh **pending** and click **Resolve**, or use the Audit tab.")

        try:
            while True:
                tag, val = st.session_state.gk_queue.get_nowait()
                if tag == "ok":
                    st.session_state.gk_last = val
                else:
                    st.session_state.gk_err = val
        except queue.Empty:
            pass
        if st.session_state.get("gk_err"):
            st.error(st.session_state.gk_err)
        if st.session_state.get("gk_last"):
            st.success("Gatekeeper result:")
            st.json(st.session_state.gk_last)

        st.markdown("---")
        st.markdown("**Or:** refresh pending + resolve (non-blocking caller pattern)")
        if st.button("Refresh pending (Gate tab)", key="gk_ref"):
            try:
                st.session_state.gk_pending = java_api.list_pending_gatekeeper_actions(_base_url())
            except Exception as e:
                st.error(str(e))
        gp = st.session_state.get("gk_pending") or []
        if gp:
            st.dataframe(pd.DataFrame(gp), use_container_width=True)
        with st.form("gk_resolve"):
            aid = st.text_input("actionId", value=gp[0].get("actionId", "") if gp else "")
            dec = st.radio("Decision", ["Approve", "Reject"], horizontal=True, key="gk_dec")
            if st.form_submit_button("Resolve"):
                try:
                    java_api.resolve_gatekeeper(
                        _base_url(),
                        action_id=aid.strip(),
                        approved=(dec == "Approve"),
                    )
                    st.success("OK")
                except Exception as e:
                    st.error(str(e))

    with tab_eval:
        st.subheader("DeepEval / LLM-as-judge")
        st.write(
            "Runs `run_evaluation` with the same mocks as the CLI evaluator. "
            "Requires `OPENAI_API_KEY` (and optional DeepEval keys)."
        )
        max_sc = st.number_input("max_scenarios", min_value=1, max_value=10, value=1)
        if st.button("Run evaluation (may take minutes)"):
            try:
                from aegis_agent.evaluator import JUDGE_MODEL, run_evaluation

                def patch_fetcher(mock_fn: Any) -> None:
                    clients.fetch_invoice_data_from_api = mock_fn
                    audit_nodes.fetch_invoice_data_from_api = mock_fn

                def patch_gatekeeper(mock_fn: Any) -> None:
                    clients.trigger_java_gatekeeper = mock_fn
                    audit_nodes.trigger_java_gatekeeper = mock_fn

                judge_model = os.environ.get("DEEPEVAL_JUDGE_MODEL", JUDGE_MODEL)
                with st.spinner("Evaluating..."):
                    results = run_evaluation(
                        patch_fetcher=patch_fetcher,
                        patch_gatekeeper=patch_gatekeeper,
                        judge_model=judge_model,
                        max_scenarios=int(max_sc),
                    )
                avg_f = sum(r["faithfulness"]["score"] for r in results) / len(results) if results else 0.0
                avg_c = sum(r["completeness"]["score"] for r in results) / len(results) if results else 0.0
                report = {
                    "judge_model": judge_model,
                    "num_scenarios": len(results),
                    "summary": {
                        "average_faithfulness_score": round(avg_f, 4),
                        "average_completeness_score": round(avg_c, 4),
                    },
                    "scenarios": results,
                }
                st.json(report)
            except Exception as e:
                st.error(f"{e}\n{traceback.format_exc()}")


if __name__ == "__main__":
    main()
