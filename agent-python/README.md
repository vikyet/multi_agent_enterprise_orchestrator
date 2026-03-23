# Aegis Agent (Python) — LangGraph workflow

LangGraph workflow with **AuditorAgent** (SQL analysis), **ResearchAgent** (Tavily market prices), **Supervisor**, and **human_approval** that triggers the Java Gatekeeper (WebSocket/STOMP) when price discrepancy > 15%.

## State

- **task_history**: list of step messages (reducer: append).
- **current_discrepancies**: list of `{ invoice_id, invoice_price, market_price, pct_difference, description }` (reducer: append).
- **approval_status**: `{ status, action_id, message }` after human approval (pending / approved / rejected).

## Nodes

| Node            | Role |
|-----------------|------|
| **Supervisor**  | Decides next worker: Auditor (SQL), Research (Tavily), or end. |
| **AuditorAgent**| SQL analysis: load invoice data; then compare invoice price vs market price; if diff > 15% add discrepancy and route to human_approval. |
| **ResearchAgent** | Tavily API: find market price for current invoice. |
| **human_approval** | Calls Java `POST /api/gatekeeper/execute` (Gatekeeper); request blocks until frontend approves via STOMP. |

## Conditional edge

- **After Auditor**: if latest discrepancy has `pct_difference > 15%` → **human_approval** (triggers Java WebSocket flow); else → **supervisor**.

## Run

```bash
cd agent-python
pip install -e .
```

Optional env:

- `TAVILY_API_KEY` — for ResearchAgent (Tavily). If unset, a placeholder market price is used.
- `JAVA_GATEKEEPER_URL` — Java backend base URL (default `http://localhost:8080`) for human_approval.
- `INVOICE_DATA_URL` — URL for invoice data (or `mock` for stub data).

```bash
python -c "
from aegis_agent.graph import build_audit_graph
g = build_audit_graph()
out = g.invoke({})
print('task_history:', out.get('task_history'))
print('current_discrepancies:', out.get('current_discrepancies'))
print('approval_status:', out.get('approval_status'))
"
```

## Flow summary

1. **START** → **supervisor** → (route) → **auditor**.
2. **auditor** (SQL) → sets `current_invoice_id`, `current_invoice_price` → **supervisor**.
3. **supervisor** → **research** (Tavily) → sets `market_price` → **supervisor**.
4. **supervisor** → **auditor** (compare).
5. **auditor**: if `pct_difference > 15%` → **human_approval** (Java Gatekeeper); else → **supervisor**.
6. **human_approval** → **supervisor** → … → **END**.

---

## Evaluation (DeepEval + Judge LLM)

The **evaluator** runs 10 mock vendor audit scenarios through the workflow and uses a **Judge LLM (GPT-4o)** to evaluate the AuditorAgent output:

- **Faithfulness** (DeepEval): did the auditor hallucinate data not in the retrieval context (MySQL-like ground truth)?
- **Completeness**: does the output include required elements (invoice id, prices, pct difference, description) and fully address the audit?

### Run the evaluator (JSON report)

Requires **OPENAI_API_KEY** for the Judge LLM.

```bash
# Report to stdout
python -m aegis_agent.evaluator

# Report to file
DEEPEVAL_REPORT_PATH=evaluation_report.json python -m aegis_agent.evaluator
```

Optional env: **DEEPEVAL_JUDGE_MODEL** (default `gpt-4o`).

### Test suite (pytest)

```bash
# With API key: runs 10 scenarios and writes report to tmp_path
OPENAI_API_KEY=sk-... pytest tests/test_evaluator.py -v
```

Report shape: `{ "judge_model", "num_scenarios": 10, "summary": { "average_faithfulness_score", "average_completeness_score" }, "scenarios": [ { "scenario_id", "input", "actual_output", "faithfulness": { "score", "reason" }, "completeness": { "score", "reason" } }, ... ] }`.

---

## Streamlit UI

Web frontend for browsing vendors/invoices, running the audit workflow, resolving Gatekeeper actions over HTTP, and running the evaluator.

**Prerequisites:** Java backend (`backend-java`) with MySQL + Redis; set `JAVA_GATEKEEPER_URL` if not `http://localhost:8080`.

```bash
cd agent-python
pip install -e ".[ui]"
streamlit run streamlit_app/app.py
```

Open the URL shown (usually `http://localhost:8501`). Use **Data** to load `/api/vendors` and `/api/invoices`; use **Audit workflow** to run LangGraph in a background thread and **Refresh pending list** → **Submit decision** when the Gatekeeper blocks; use **Gatekeeper** for manual `UPDATE_INVOICE_STATUS` tests.
