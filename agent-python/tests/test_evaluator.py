"""
Test suite: run a small subset of mock vendor audit scenarios through the LangGraph workflow
and evaluate AuditorAgent output with DeepEval (Faithfulness) and Judge LLM (Completeness).
Uses 1 scenario with a 120s timeout to avoid stuck runs and Cursor crashes.
"""

import json
import os
from pathlib import Path

import pytest

from aegis_agent.evaluator import run_evaluation

# Single scenario to keep test fast and avoid resource spikes (1 workflow + 1 faithfulness + 1 completeness LLM call)
EVALUATOR_TEST_SCENARIOS = 1


@pytest.fixture
def patch_clients():
    """Patch invoice fetcher and gatekeeper so workflow uses scenario data and does not call Java."""
    from aegis_agent import clients, nodes

    def patch_fetcher(mock_fn):
        clients.fetch_invoice_data_from_api = mock_fn
        nodes.fetch_invoice_data_from_api = mock_fn

    def patch_gatekeeper(mock_fn):
        clients.trigger_java_gatekeeper = mock_fn
        nodes.trigger_java_gatekeeper = mock_fn

    return patch_fetcher, patch_gatekeeper


@pytest.mark.skipif(
    not os.environ.get("OPENAI_API_KEY"),
    reason="OPENAI_API_KEY required for Judge LLM (GPT-4o)",
)
@pytest.mark.timeout(120)
def test_evaluator_produces_report(patch_clients, tmp_path):
    """Run evaluation on 1 scenario and assert report has faithfulness and completeness."""
    patch_fetcher, patch_gatekeeper = patch_clients
    report_path = str(tmp_path / "evaluation_report.json")
    os.environ["DEEPEVAL_REPORT_PATH"] = report_path
    try:
        results = run_evaluation(
            patch_fetcher=patch_fetcher,
            patch_gatekeeper=patch_gatekeeper,
            judge_model=os.environ.get("DEEPEVAL_JUDGE_MODEL", "gpt-4o"),
            max_scenarios=EVALUATOR_TEST_SCENARIOS,
        )
    finally:
        os.environ.pop("DEEPEVAL_REPORT_PATH", None)

    assert len(results) == EVALUATOR_TEST_SCENARIOS
    for r in results:
        assert "scenario_id" in r
        assert "input" in r
        assert "actual_output" in r
        assert "faithfulness" in r
        assert "score" in r["faithfulness"]
        assert "reason" in r["faithfulness"]
        assert "completeness" in r
        assert "score" in r["completeness"]
        assert "reason" in r["completeness"]

    n = len(results)
    avg_f = sum(x["faithfulness"]["score"] for x in results) / n
    avg_c = sum(x["completeness"]["score"] for x in results) / n
    report = {
        "judge_model": os.environ.get("DEEPEVAL_JUDGE_MODEL", "gpt-4o"),
        "num_scenarios": n,
        "summary": {"average_faithfulness_score": round(avg_f, 4), "average_completeness_score": round(avg_c, 4)},
        "scenarios": results,
    }
    Path(report_path).write_text(json.dumps(report, indent=2))
    assert Path(report_path).exists()
