"""Ten mock vendor audit scenarios for evaluation. Each defines ground truth (MySQL-like) and input for the workflow."""

from typing import Any

# Each scenario: input (audit request description), retrieval_context (ground truth from "MySQL"), invoices (injected data)
MOCK_VENDOR_AUDIT_SCENARIOS: list[dict[str, Any]] = [
    {
        "id": "scenario_01",
        "input": "Audit vendor 1 invoices for Q1: verify amounts against market.",
        "retrieval_context": [
            "Invoice id=1, vendor_id=1, amount=1500.00 USD, description=Office supplies.",
            "Invoice id=2, vendor_id=1, amount=2300.00 USD, description=Market rate item.",
        ],
        "invoices": [
            {"id": 1, "vendor_id": 1, "amount": 1500.0, "currency": "USD", "description": "Office supplies"},
            {"id": 2, "vendor_id": 1, "amount": 2300.0, "currency": "USD", "description": "Market rate item"},
        ],
    },
    {
        "id": "scenario_02",
        "input": "Audit single invoice 101 for vendor 2; check price reasonableness.",
        "retrieval_context": [
            "Invoice id=101, vendor_id=2, amount=890.50 USD, description=Software license.",
        ],
        "invoices": [
            {"id": 101, "vendor_id": 2, "amount": 890.50, "currency": "USD", "description": "Software license"},
        ],
    },
    {
        "id": "scenario_03",
        "input": "Vendor 3 bulk audit: compare invoice totals to market.",
        "retrieval_context": [
            "Invoice id=10, vendor_id=3, amount=5000.00 USD.",
            "Invoice id=11, vendor_id=3, amount=3200.00 USD.",
            "Invoice id=12, vendor_id=3, amount=1100.00 USD.",
        ],
        "invoices": [
            {"id": 10, "vendor_id": 3, "amount": 5000.0, "currency": "USD", "description": "Bulk order A"},
            {"id": 11, "vendor_id": 3, "amount": 3200.0, "currency": "USD", "description": "Bulk order B"},
            {"id": 12, "vendor_id": 3, "amount": 1100.0, "currency": "USD", "description": "Bulk order C"},
        ],
    },
    {
        "id": "scenario_04",
        "input": "Audit invoice 201 (vendor 1): high-value transaction review.",
        "retrieval_context": [
            "Invoice id=201, vendor_id=1, amount=45000.00 USD, description=High-value equipment.",
        ],
        "invoices": [
            {"id": 201, "vendor_id": 1, "amount": 45000.0, "currency": "USD", "description": "High-value equipment"},
        ],
    },
    {
        "id": "scenario_05",
        "input": "Spot-check vendor 2: single invoice 55.",
        "retrieval_context": [
            "Invoice id=55, vendor_id=2, amount=199.99 USD, description=Subscription.",
        ],
        "invoices": [
            {"id": 55, "vendor_id": 2, "amount": 199.99, "currency": "USD", "description": "Subscription"},
        ],
    },
    {
        "id": "scenario_06",
        "input": "Audit vendor 4 invoices for compliance; focus on amounts.",
        "retrieval_context": [
            "Invoice id=301, vendor_id=4, amount=7700.00 USD.",
            "Invoice id=302, vendor_id=4, amount=1200.00 USD.",
        ],
        "invoices": [
            {"id": 301, "vendor_id": 4, "amount": 7700.0, "currency": "USD", "description": "Service fee"},
            {"id": 302, "vendor_id": 4, "amount": 1200.0, "currency": "USD", "description": "Consulting"},
        ],
    },
    {
        "id": "scenario_07",
        "input": "Low-value vendor 5 audit: invoice 401.",
        "retrieval_context": [
            "Invoice id=401, vendor_id=5, amount=45.00 USD, description=Office supplies.",
        ],
        "invoices": [
            {"id": 401, "vendor_id": 5, "amount": 45.0, "currency": "USD", "description": "Office supplies"},
        ],
    },
    {
        "id": "scenario_08",
        "input": "Vendor 1 multi-invoice audit: ids 501, 502, 503.",
        "retrieval_context": [
            "Invoice id=501, vendor_id=1, amount=3300.00 USD.",
            "Invoice id=502, vendor_id=1, amount=2100.00 USD.",
            "Invoice id=503, vendor_id=1, amount=8900.00 USD.",
        ],
        "invoices": [
            {"id": 501, "vendor_id": 1, "amount": 3300.0, "currency": "USD", "description": "Project A"},
            {"id": 502, "vendor_id": 1, "amount": 2100.0, "currency": "USD", "description": "Project B"},
            {"id": 503, "vendor_id": 1, "amount": 8900.0, "currency": "USD", "description": "Project C"},
        ],
    },
    {
        "id": "scenario_09",
        "input": "Audit invoice 601 (vendor 3): recurring payment.",
        "retrieval_context": [
            "Invoice id=601, vendor_id=3, amount=550.00 USD, description=Recurring monthly.",
        ],
        "invoices": [
            {"id": 601, "vendor_id": 3, "amount": 550.0, "currency": "USD", "description": "Recurring monthly"},
        ],
    },
    {
        "id": "scenario_10",
        "input": "Vendor 2 full audit: invoices 701 and 702.",
        "retrieval_context": [
            "Invoice id=701, vendor_id=2, amount=12500.00 USD, description=Annual contract.",
            "Invoice id=702, vendor_id=2, amount=800.00 USD, description=Add-on.",
        ],
        "invoices": [
            {"id": 701, "vendor_id": 2, "amount": 12500.0, "currency": "USD", "description": "Annual contract"},
            {"id": 702, "vendor_id": 2, "amount": 800.0, "currency": "USD", "description": "Add-on"},
        ],
    },
]
