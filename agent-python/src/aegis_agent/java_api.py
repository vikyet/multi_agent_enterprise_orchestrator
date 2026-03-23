"""HTTP client helpers for the Java Aegis backend (REST APIs used by Streamlit)."""

from __future__ import annotations

import os
from typing import Any

import httpx


def default_base_url() -> str:
    return os.environ.get("JAVA_GATEKEEPER_URL", "http://localhost:8080").rstrip("/")


def list_vendors(base_url: str, *, name_filter: str | None = None, timeout: float = 30.0) -> list[dict[str, Any]]:
    url = f"{base_url.rstrip('/')}/api/vendors"
    params = {}
    if name_filter:
        params["nameFilter"] = name_filter
    with httpx.Client(timeout=timeout) as client:
        r = client.get(url, params=params)
        r.raise_for_status()
        return list(r.json())


def get_vendor(base_url: str, vendor_id: int, *, timeout: float = 30.0) -> dict[str, Any]:
    url = f"{base_url.rstrip('/')}/api/vendors/{vendor_id}"
    with httpx.Client(timeout=timeout) as client:
        r = client.get(url)
        r.raise_for_status()
        return r.json()


def list_invoices(base_url: str, *, status: str | None = None, timeout: float = 60.0) -> list[dict[str, Any]]:
    url = f"{base_url.rstrip('/')}/api/invoices"
    params = {}
    if status:
        params["status"] = status
    with httpx.Client(timeout=timeout) as client:
        r = client.get(url, params=params)
        r.raise_for_status()
        data = r.json()
        if isinstance(data, dict) and "error" in data:
            raise ValueError(data.get("error", "Unknown error"))
        return list(data)


def get_invoice(base_url: str, invoice_id: int, *, timeout: float = 30.0) -> dict[str, Any]:
    url = f"{base_url.rstrip('/')}/api/invoices/{invoice_id}"
    with httpx.Client(timeout=timeout) as client:
        r = client.get(url)
        r.raise_for_status()
        return r.json()


def list_pending_gatekeeper_actions(base_url: str, *, timeout: float = 15.0) -> list[dict[str, Any]]:
    url = f"{base_url.rstrip('/')}/api/gatekeeper/pending-actions"
    with httpx.Client(timeout=timeout) as client:
        r = client.get(url)
        r.raise_for_status()
        return list(r.json())


def resolve_gatekeeper(
    base_url: str,
    *,
    action_id: str,
    approved: bool,
    reason: str | None = None,
    timeout: float = 30.0,
) -> None:
    url = f"{base_url.rstrip('/')}/api/gatekeeper/resolve"
    body: dict[str, Any] = {"actionId": action_id, "approved": approved}
    if reason is not None:
        body["reason"] = reason
    with httpx.Client(timeout=timeout) as client:
        r = client.post(url, json=body)
        r.raise_for_status()


def submit_gatekeeper_execute(
    base_url: str,
    *,
    action_type: str,
    payload: dict[str, Any],
    source: str = "streamlit-ui",
    timeout: float = 300.0,
) -> dict[str, Any]:
    """POST /api/gatekeeper/execute — blocks until approved/rejected (same as Python agent)."""
    url = f"{base_url.rstrip('/')}/api/gatekeeper/execute"
    with httpx.Client(timeout=timeout) as client:
        r = client.post(
            url,
            json={"actionType": action_type, "payload": payload},
            headers={"X-Agent-Source": source},
        )
        r.raise_for_status()
        return r.json()
