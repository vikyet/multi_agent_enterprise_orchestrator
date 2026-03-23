"""LangGraph nodes: AuditorAgent, ResearchAgent, Supervisor, human_approval."""

from __future__ import annotations

import os
from typing import Any

from aegis_agent.clients import fetch_invoice_data_from_api, trigger_java_gatekeeper
from aegis_agent.state import AuditState, Discrepancy

# Default: fetch from Java API or use mock
JAVA_BASE_URL = os.environ.get("JAVA_GATEKEEPER_URL", "http://localhost:8080")
INVOICE_DATA_BASE_URL = os.environ.get("INVOICE_DATA_URL", "mock")
DISCREPANCY_THRESHOLD_PCT = 15.0


def supervisor_node(state: AuditState) -> dict[str, Any]:
    """
    Supervisor: decides which worker to call next based on state.
    - If no current_invoice_id / no market_price yet: route to auditor (to get invoice) or research (to get market price).
    - If we have both invoice price and market price: route to auditor to compute discrepancy.
    - Otherwise route to research to fetch market price.
    """
    task_history = list(state.get("task_history") or [])
    current_invoice_id = state.get("current_invoice_id")
    current_invoice_price = state.get("current_invoice_price")
    market_price = state.get("market_price")

    if current_invoice_id is None and not task_history:
        task_history.append("Supervisor: starting audit; sending to Auditor for SQL analysis.")
        return {
            "task_history": task_history,
            "next_agent": "auditor",
        }
    if market_price is None and current_invoice_id is not None and current_invoice_price is not None:
        task_history.append("Supervisor: invoice data ready; sending to Research for market price.")
        return {
            "task_history": task_history,
            "next_agent": "research",
        }
    if current_invoice_id is not None and market_price is not None and current_invoice_price is not None:
        task_history.append("Supervisor: market price ready; sending to Auditor to compare.")
        return {
            "task_history": task_history,
            "next_agent": "auditor",
        }
    task_history.append("Supervisor: audit cycle complete.")
    return {
        "task_history": task_history,
        "next_agent": "__end__",
    }


def auditor_agent_node(state: AuditState) -> dict[str, Any]:
    """
    AuditorAgent: specialized in SQL analysis.
    - First call: fetch invoice data (SQL/API), set current_invoice_id and current_invoice_price.
    - Second call (after Research): compute price difference; if > 15%, add to current_discrepancies.
    """
    task_history = list(state.get("task_history") or [])
    current_invoice_id = state.get("current_invoice_id")
    current_invoice_price = state.get("current_invoice_price")
    market_price = state.get("market_price")
    discrepancies = list(state.get("current_discrepancies") or [])

    # Phase 1: fetch invoice data (SQL analysis)
    if current_invoice_id is None or current_invoice_price is None:
        invoices = fetch_invoice_data_from_api(INVOICE_DATA_BASE_URL)
        if not invoices:
            task_history.append("Auditor: no invoices to audit.")
            return {"task_history": task_history, "next_agent": "__end__"}
        inv = invoices[0]
        inv_id = int(inv["id"])
        amount = float(inv.get("amount", 0))
        task_history.append(f"Auditor (SQL analysis): loaded invoice id={inv_id} amount={amount}.")
        return {
            "task_history": task_history,
            "current_invoice_id": inv_id,
            "current_invoice_price": amount,
            "next_agent": "supervisor",
        }

    # Phase 2: compare with market price
    if market_price is None:
        task_history.append("Auditor: no market price yet; waiting for Research.")
        return {"task_history": task_history, "next_agent": "supervisor"}

    inv_price = current_invoice_price
    pct_diff = abs(inv_price - market_price) / market_price * 100.0 if market_price else 0.0
    task_history.append(
        f"Auditor: invoice price={inv_price}, market price={market_price}, diff={pct_diff:.1f}%."
    )

    if pct_diff > DISCREPANCY_THRESHOLD_PCT:
        d: Discrepancy = {
            "invoice_id": current_invoice_id,
            "invoice_price": inv_price,
            "market_price": market_price,
            "pct_difference": pct_diff,
            "description": f"Price difference {pct_diff:.1f}% exceeds {DISCREPANCY_THRESHOLD_PCT}% threshold.",
        }
        discrepancies.append(d)
        task_history.append(
            f"Auditor: discrepancy > {DISCREPANCY_THRESHOLD_PCT}% -> routing to human_approval."
        )
        return {
            "task_history": task_history,
            "current_discrepancies": discrepancies,
            "next_agent": "human_approval",
        }

    task_history.append("Auditor: discrepancy within threshold; no human approval needed.")
    return {
        "task_history": task_history,
        "next_agent": "supervisor",
    }


def research_agent_node(state: AuditState) -> dict[str, Any]:
    """
    ResearchAgent: use Tavily API to find market price for the current invoice.
    """
    task_history = list(state.get("task_history") or [])
    current_invoice_id = state.get("current_invoice_id")
    current_invoice_price = state.get("current_invoice_price")

    if current_invoice_id is None or current_invoice_price is None:
        task_history.append("Research: no invoice in state; skipping.")
        return {"task_history": task_history, "next_agent": "supervisor"}

    api_key = os.environ.get("TAVILY_API_KEY")
    if not api_key:
        # Fallback for dev: use a simple heuristic (e.g. 90% of invoice price)
        market_price = round(current_invoice_price * 0.9, 2)
        task_history.append(f"Research (no Tavily key): using placeholder market price {market_price}.")
        return {
            "task_history": task_history,
            "market_price": market_price,
            "next_agent": "supervisor",
        }

    try:
        from tavily import TavilyClient

        client = TavilyClient(api_key=api_key)
        # Search for market price / comparable price (query can include invoice description if in state)
        response = client.search(
            query=f"current market price USD for invoice amount {current_invoice_price}",
            search_depth="basic",
            max_results=3,
        )
        # Extract a numeric "market price" from results (simplified: use first number found or fallback)
        market_price = current_invoice_price
        for r in (response.get("results") or [])[:3]:
            content = (r.get("content") or "").lower()
            # Naive: look for dollar amount; in production use structured extraction
            import re
            m = re.search(r"\$?\s*([\d,]+(?:\.\d{2})?)", content)
            if m:
                market_price = float(m.group(1).replace(",", ""))
                break
        task_history.append(f"Research (Tavily): market price ~{market_price} for invoice {current_invoice_id}.")
        return {
            "task_history": task_history,
            "market_price": market_price,
            "next_agent": "supervisor",
        }
    except Exception as e:
        task_history.append(f"Research (Tavily error): {e}; using fallback.")
        return {
            "task_history": task_history,
            "market_price": round(current_invoice_price * 0.9, 2),
            "next_agent": "supervisor",
        }


def human_approval_node(state: AuditState) -> dict[str, Any]:
    """
    Human approval: trigger the Java WebSocket (Gatekeeper).
    Calls POST /api/gatekeeper/execute with UPDATE_INVOICE_STATUS; Java holds until frontend approves via STOMP.
    """
    task_history = list(state.get("task_history") or [])
    discrepancies = list(state.get("current_discrepancies") or [])
    if not discrepancies:
        return {
            "task_history": task_history + ["Human approval: no discrepancies to submit."],
            "approval_status": {"status": "rejected", "action_id": None, "message": "No discrepancies"},
            "next_agent": "supervisor",
        }

    d = discrepancies[-1]
    invoice_id = d["invoice_id"]
    # Example: request to mark for review or update status; payload matches Java Gatekeeper contract
    payload = {"invoiceId": invoice_id, "status": "PENDING"}

    try:
        result = trigger_java_gatekeeper(
            base_url=JAVA_BASE_URL,
            action_type="UPDATE_INVOICE_STATUS",
            payload=payload,
            source="aegis-audit-agent",
        )
        approved = result.get("approved", False)
        message = result.get("message", "")
        action_id = result.get("actionId", "")
        task_history.append(
            f"Human approval (Java Gatekeeper): actionId={action_id} approved={approved} message={message}"
        )
        return {
            "task_history": task_history,
            "approval_status": {
                "status": "approved" if approved else "rejected",
                "action_id": action_id,
                "message": message,
            },
            "next_agent": "supervisor",
        }
    except Exception as e:
        task_history.append(f"Human approval (Gatekeeper error): {e}")
        return {
            "task_history": task_history,
            "approval_status": {"status": "rejected", "action_id": None, "message": str(e)},
            "next_agent": "supervisor",
        }
