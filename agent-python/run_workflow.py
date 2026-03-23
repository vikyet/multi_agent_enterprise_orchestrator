#!/usr/bin/env python3
"""Run the audit workflow once and print state."""

from aegis_agent.graph import build_audit_graph


def main() -> None:
    graph = build_audit_graph()
    initial: dict = {}
    result = graph.invoke(initial)
    print("--- task_history ---")
    for line in result.get("task_history") or []:
        print(line)
    print("\n--- current_discrepancies ---")
    for d in result.get("current_discrepancies") or []:
        print(d)
    print("\n--- approval_status ---")
    print(result.get("approval_status"))


if __name__ == "__main__":
    main()
