"""LangGraph workflow: Supervisor, AuditorAgent, ResearchAgent, human_approval with conditional edges."""

from __future__ import annotations

from langgraph.graph import END, START, StateGraph

from aegis_agent.nodes import (
    auditor_agent_node,
    human_approval_node,
    research_agent_node,
    supervisor_node,
)
from aegis_agent.state import AuditState

# Threshold for routing to human approval (must match nodes.DISCREPANCY_THRESHOLD_PCT)
HUMAN_APPROVAL_THRESHOLD_PCT = 15.0


def route_after_supervisor(state: AuditState) -> str:
    """Route from Supervisor to next node based on state.next_agent."""
    next_agent = state.get("next_agent") or "auditor"
    return next_agent if next_agent != "__end__" else "__end__"


def route_after_auditor(state: AuditState) -> str:
    """
    Conditional edge: if Auditor found a price difference > 15%, route to human_approval
    (which triggers the Java WebSocket Gatekeeper). Otherwise return to supervisor.
    """
    discrepancies = state.get("current_discrepancies") or []
    if not discrepancies:
        return "supervisor"
    last = discrepancies[-1]
    if last.get("pct_difference", 0) > HUMAN_APPROVAL_THRESHOLD_PCT:
        return "human_approval"
    return "supervisor"


def build_audit_graph() -> StateGraph:
    """Build and return the compiled audit workflow graph."""
    builder = StateGraph(AuditState)

    builder.add_node("supervisor", supervisor_node)
    builder.add_node("auditor", auditor_agent_node)
    builder.add_node("research", research_agent_node)
    builder.add_node("human_approval", human_approval_node)

    builder.add_edge(START, "supervisor")

    builder.add_conditional_edges(
        "supervisor",
        route_after_supervisor,
        {
            "auditor": "auditor",
            "research": "research",
            "human_approval": "human_approval",
            "__end__": END,
        },
    )

    builder.add_conditional_edges(
        "auditor",
        route_after_auditor,
        {
            "human_approval": "human_approval",
            "supervisor": "supervisor",
        },
    )

    builder.add_edge("research", "supervisor")
    builder.add_edge("human_approval", "supervisor")

    return builder.compile()
