"""Clients for SQL/data and Java Gatekeeper. Injectable for testing."""

from typing import Any

import httpx


def fetch_invoice_data_from_api(base_url: str, invoice_id: int | None = None) -> list[dict[str, Any]]:
    """
    Fetch invoice data (e.g. from Java backend or DB).
    If your Java app exposes GET /api/invoices or similar, set base_url and use it.
    Otherwise returns mock data for development.
    """
    if not base_url or base_url == "mock":
        # Stub: mock invoice for SQL analysis demo
        return [
            {"id": 1, "vendor_id": 1, "amount": 1500.0, "currency": "USD", "description": "Office supplies"},
            {"id": 2, "vendor_id": 1, "amount": 2300.0, "currency": "USD", "description": "Market rate item"},
        ]
    try:
        url = f"{base_url.rstrip('/')}/api/invoices" if invoice_id is None else f"{base_url.rstrip('/')}/api/invoices/{invoice_id}"
        with httpx.Client(timeout=10.0) as client:
            r = client.get(url)
            r.raise_for_status()
            data = r.json()
            return data if isinstance(data, list) else [data]
    except Exception:
        return [
            {"id": 1, "vendor_id": 1, "amount": 1500.0, "currency": "USD", "description": "Office supplies"},
        ]


def trigger_java_gatekeeper(
    base_url: str,
    action_type: str,
    payload: dict[str, Any],
    source: str = "aegis-audit-agent",
    timeout_seconds: float = 300.0,
) -> dict[str, Any]:
    """
    Call the Java Gatekeeper REST API. Blocks until the frontend approves/rejects via WebSocket (STOMP).
    Returns the GatekeeperResult JSON.
    """
    url = f"{base_url.rstrip('/')}/api/gatekeeper/execute"
    with httpx.Client(timeout=timeout_seconds) as client:
        r = client.post(
            url,
            json={"actionType": action_type, "payload": payload},
            headers={"X-Agent-Source": source},
        )
        r.raise_for_status()
        return r.json()
