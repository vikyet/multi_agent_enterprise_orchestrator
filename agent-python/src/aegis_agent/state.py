"""State schema for the audit workflow graph."""

from typing import Annotated, Literal, TypedDict
from operator import add


class Discrepancy(TypedDict):
    """A single price discrepancy found by the Auditor."""

    invoice_id: int
    invoice_price: float
    market_price: float
    pct_difference: float
    description: str


class ApprovalStatus(TypedDict):
    """Result of human approval (Gatekeeper)."""

    status: Literal["pending", "approved", "rejected"]
    action_id: str | None
    message: str | None


class AuditState(TypedDict, total=False):
    """Graph state: task_history, current_discrepancies, approval_status."""

    task_history: Annotated[list[str], add]
    current_discrepancies: Annotated[list[Discrepancy], add]
    approval_status: ApprovalStatus | None
    # Internal: current invoice id being audited, market price from Research
    current_invoice_id: int | None
    current_invoice_price: float | None
    market_price: float | None
    # Next agent to run (set by Supervisor)
    next_agent: str | None
