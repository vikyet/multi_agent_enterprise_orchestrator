"""
Evaluator module using DeepEval and a Judge LLM (GPT-4o).

Runs 10 mock vendor audit scenarios through the LangGraph workflow,
then evaluates the AuditorAgent output for Faithfulness (no hallucination vs MySQL context)
and Completeness (required fields and full audit coverage). Outputs a JSON report.
"""

from __future__ import annotations

import json
import os
import sys
from typing import Any

# DeepEval and Judge
from deepeval.metrics import FaithfulnessMetric
from deepeval.test_case import LLMTestCase

# Workflow and scenarios
from aegis_agent.graph import build_audit_graph
from aegis_agent.scenarios import MOCK_VENDOR_AUDIT_SCENARIOS

# Judge model for both metrics
JUDGE_MODEL = os.environ.get("DEEPEVAL_JUDGE_MODEL", "gpt-4o")


def _format_auditor_output(state: dict[str, Any]) -> str:
    """Format workflow final state as the AuditorAgent output string for evaluation."""
    lines: list[str] = []
    for msg in state.get("task_history") or []:
        lines.append(msg)
    discrepancies = state.get("current_discrepancies") or []
    if discrepancies:
        lines.append("\nDiscrepancies:")
        for d in discrepancies:
            lines.append(
                f"  - invoice_id={d.get('invoice_id')}, "
                f"invoice_price={d.get('invoice_price')}, market_price={d.get('market_price')}, "
                f"pct_difference={d.get('pct_difference')}%, description={d.get('description', '')}"
            )
    approval = state.get("approval_status")
    if approval:
        lines.append(f"\nApproval status: {approval.get('status')} - {approval.get('message') or ''}")
    return "\n".join(lines) if lines else "(no output)"


def _run_workflow_for_scenario(
    scenario: dict[str, Any],
    *,
    patch_fetcher: Any,
    patch_gatekeeper: Any,
) -> dict[str, Any]:
    """Run the LangGraph workflow once with scenario-specific mocks; return final state."""
    invoices = scenario["invoices"]

    def mock_fetch(base_url: str, invoice_id: int | None = None) -> list[dict[str, Any]]:
        return invoices

    def mock_gatekeeper(
        base_url: str,
        action_type: str,
        payload: dict[str, Any],
        source: str = "aegis-audit-agent",
        timeout_seconds: float = 300.0,
    ) -> dict[str, Any]:
        return {
            "actionId": "eval-mock",
            "approved": True,
            "message": "Approved (evaluation mock)",
            "result": payload,
        }

    patch_fetcher(mock_fetch)
    patch_gatekeeper(mock_gatekeeper)

    graph = build_audit_graph()
    result = graph.invoke({})
    return result


def _completeness_judge(
    input_text: str,
    actual_output: str,
    retrieval_context: list[str],
    model: str = JUDGE_MODEL,
) -> tuple[float, str]:
    """
    Use Judge LLM (GPT-4o) to score Completeness of the Auditor output (0-1) and return reason.
    Completeness: does the output include required elements (invoice id, prices, pct difference,
    description) and fully address the audit scenario?
    """
    try:
        from openai import OpenAI

        client = OpenAI()
        context_str = "\n".join(retrieval_context)
        prompt = f"""You are an evaluation judge for a vendor audit system. Score the COMPLETENESS of the auditor's output.

Input (audit request): {input_text}

Ground truth context (MySQL-like data the auditor could use): 
{context_str}

Auditor's actual output:
{actual_output}

Completeness means: (1) The output includes required audit elements: invoice id, invoice price, market price (or placeholder), percent difference when applicable, and a clear description. (2) The output fully addresses the audit scenario (no missing steps or omitted invoices that should have been audited).

Respond in JSON only, no markdown:
{{"score": <float 0.0 to 1.0>, "reason": "<one or two sentences explaining the completeness score>"}}
"""
        resp = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0,
        )
        content = (resp.choices[0].message.content or "").strip()
        # Parse JSON from response (allow markdown code block)
        if "```" in content:
            content = content.split("```")[1].replace("json", "").strip()
        data = json.loads(content)
        score = float(data.get("score", 0.0))
        reason = str(data.get("reason", ""))
        return (max(0.0, min(1.0, score)), reason)
    except Exception as e:
        return (0.0, f"Completeness judge error: {e}")


def run_evaluation(
    *,
    patch_fetcher: Any,
    patch_gatekeeper: Any,
    judge_model: str = JUDGE_MODEL,
    max_scenarios: int | None = None,
) -> list[dict[str, Any]]:
    """
    Run scenarios through the workflow and evaluate each with Faithfulness + Completeness.
    Returns a list of result dicts (one per scenario) for the JSON report.
    If max_scenarios is set, only the first that many scenarios are run (e.g. 2 for faster tests).
    """
    faithfulness_metric = FaithfulnessMetric(
        threshold=0.5,
        model=judge_model,
        include_reason=True,
    )
    results: list[dict[str, Any]] = []
    scenarios = MOCK_VENDOR_AUDIT_SCENARIOS
    if max_scenarios is not None:
        scenarios = scenarios[:max_scenarios]

    for scenario in scenarios:
        scenario_id = scenario["id"]
        input_text = scenario["input"]
        retrieval_context = scenario["retrieval_context"]

        # Run workflow with scenario-specific mock data
        state = _run_workflow_for_scenario(
            scenario,
            patch_fetcher=patch_fetcher,
            patch_gatekeeper=patch_gatekeeper,
        )
        actual_output = _format_auditor_output(state)

        # Faithfulness (DeepEval): did the auditor hallucinate data not in retrieval_context?
        test_case = LLMTestCase(
            input=input_text,
            actual_output=actual_output,
            retrieval_context=retrieval_context,
        )
        faithfulness_metric.measure(test_case)
        faithfulness_score = getattr(faithfulness_metric, "score", 0.0) or 0.0
        faithfulness_reason = getattr(faithfulness_metric, "reason", "") or ""

        # Completeness (Judge LLM)
        completeness_score, completeness_reason = _completeness_judge(
            input_text, actual_output, retrieval_context, model=judge_model
        )

        results.append({
            "scenario_id": scenario_id,
            "input": input_text,
            "actual_output": actual_output,
            "faithfulness": {
                "score": faithfulness_score,
                "reason": faithfulness_reason,
            },
            "completeness": {
                "score": completeness_score,
                "reason": completeness_reason,
            },
        })
    return results


def main() -> int:
    """Run the test suite and write JSON report to stdout (or file if DEEPEVAL_REPORT_PATH set)."""
    from aegis_agent import clients, nodes

    def patch_fetcher(mock_fn: Any) -> None:
        clients.fetch_invoice_data_from_api = mock_fn
        nodes.fetch_invoice_data_from_api = mock_fn

    def patch_gatekeeper(mock_fn: Any) -> None:
        clients.trigger_java_gatekeeper = mock_fn
        nodes.trigger_java_gatekeeper = mock_fn

    report_path = os.environ.get("DEEPEVAL_REPORT_PATH", "")
    judge_model = os.environ.get("DEEPEVAL_JUDGE_MODEL", JUDGE_MODEL)

    results = run_evaluation(
        patch_fetcher=patch_fetcher,
        patch_gatekeeper=patch_gatekeeper,
        judge_model=judge_model,
    )

    avg_faithfulness = sum(r["faithfulness"]["score"] for r in results) / len(results) if results else 0.0
    avg_completeness = sum(r["completeness"]["score"] for r in results) / len(results) if results else 0.0

    report = {
        "judge_model": judge_model,
        "num_scenarios": len(results),
        "summary": {
            "average_faithfulness_score": round(avg_faithfulness, 4),
            "average_completeness_score": round(avg_completeness, 4),
        },
        "scenarios": results,
    }

    json_str = json.dumps(report, indent=2)
    if report_path:
        with open(report_path, "w") as f:
            f.write(json_str)
    else:
        print(json_str)
    return 0


if __name__ == "__main__":
    sys.exit(main())
