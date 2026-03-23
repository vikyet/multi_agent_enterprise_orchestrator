# Aegis MCP Server (backend-java)

Spring Boot 3.4 (Java 21) MCP server that exposes MySQL **Vendor** and **Invoices** tables as MCP **Resources** and **Tools** over **Streamable HTTP**, so external AI agents can query your data via the Model Context Protocol.

## Stack

- **Spring Boot** 3.4, **Java** 21  
- **Spring AI MCP** (`spring-ai-starter-mcp-server-webmvc`) with **Streamable HTTP** transport  
- **Spring Data JPA** + **MySQL** (existing `Vendor` and `Invoices` tables)

## MCP Transport

Communication uses **Streamable HTTP** (MCP spec 2025-03-26+). The MCP endpoint is:

- **Base URL:** `http://localhost:8080/mcp` (configurable via `spring.ai.mcp.server.streamable-http.mcp-endpoint`)

Clients use HTTP POST/GET to this endpoint; the server can stream responses via SSE when supported.

## Exposed Capabilities

### Resources (read by URI)

| URI template   | Description        |
|----------------|--------------------|
| `vendor://{id}`  | Single vendor by ID (JSON)  |
| `invoice://{id}` | Single invoice by ID (JSON)  |

### Tools (invocable by an AI agent)

| Tool                     | Description |
|--------------------------|-------------|
| `get_vendor`             | Get one vendor by ID. |
| `list_vendors`           | List all vendors; optional `nameFilter` for partial name match. |
| `get_invoice`            | Get one invoice by ID. |
| `list_invoices`          | List invoices; optional `status` (DRAFT, PENDING, PAID, OVERDUE, CANCELLED). |
| `get_invoices_by_vendor` | List all invoices for a vendor ID. |

## Configuration

- **Local credentials:** Use `application-local.yml` for local DB (and optional Redis) settings; it is gitignored. Copy `application-local.yml.example` to `application-local.yml`, set your password, then run with `-Dspring.profiles.active=local` or `mvn spring-boot:run -Dspring-boot.run.profiles=local`.
- **Database:** Set `spring.datasource.url`, `spring.datasource.username`, and `spring.datasource.password` (or env `MYSQL_USER`, `MYSQL_PASSWORD`). Default URL: `jdbc:mysql://localhost:3306/aegis`.  
- **JPA:** `ddl-auto` is set to `validate` so the app expects existing `Vendor` and `Invoices` tables; adjust entity column names in `com.aegis.entity` if your schema differs.  
- **MCP:** Streamable HTTP is enabled with `spring.ai.mcp.server.protocol=STREAMABLE` (see `application.yml`).

## Run

```bash
mvn spring-boot:run
```

Optional env vars: `MYSQL_USER`, `MYSQL_PASSWORD`, `SERVER_PORT`.

## Entity mapping (synced with sql/schema.sql)

- **vendors:** `id`, `name`, `category`, `contract_start_date`, `metadata` (JSON), `created_at`, `updated_at`.  
- **invoices:** `id`, `vendor_id`, `amount`, `currency`, `billing_date`, `status` (PENDING, FLAGGED, APPROVED), `description`, `created_at`, `updated_at`.  
- **audit_logs:** `id`, `invoice_id`, `agent_name`, `confidence_score`, `reasoning_summary`, `human_approved`, `created_at`.

---

## Gatekeeper (sensitive write actions)

Sensitive **write** actions (e.g. updating an invoice status) are intercepted by the **Gatekeeper**: the Java layer holds the request in a **Redis-backed cache**, and does **not** execute until the frontend sends an **approve/reject** over **STOMP over WebSocket**. The Python agent’s HTTP call blocks until that decision is received and the result is then returned.

### Flow

1. **Python agent** calls `POST /api/gatekeeper/execute` with a write action (e.g. `UPDATE_INVOICE_STATUS`).
2. **Gatekeeper** stores the pending action in **Redis**, blocks the HTTP request (async `DeferredResult`), and pushes a message to **STOMP** topic ` /topic/gatekeeper/pending-actions`.
3. **Frontend** (subscribed to that topic) receives the pending action and shows an approve/reject UI.
4. **Frontend** sends a STOMP message to **`/app/gatekeeper/decision`** with `{ "actionId": "<id>", "approved": true|false, "reason": "optional" }`.
5. **Gatekeeper** runs the action if approved (e.g. updates invoice in DB), completes the blocked request, and returns **`GatekeeperResult`** to the agent.

### Agent API (Python calls this)

- **POST** `/api/gatekeeper/execute`  
  - Body: `{ "actionType": "UPDATE_INVOICE_STATUS", "payload": { "invoiceId": 123, "status": "FLAGGED" } }`  
  - Optional header: `X-Agent-Source: my-agent`  
  - Response (after frontend decision): `{ "actionId", "approved", "message", "result" }`  
  - Request blocks (long-poll) until the frontend sends a decision (or timeout, default 5 minutes).

### Read-only data REST (Streamlit / HTTP clients)

Same data as MCP tools, without MCP:

- **GET** `/api/vendors` — optional query `nameFilter` (partial match).  
- **GET** `/api/vendors/{id}`  
- **GET** `/api/invoices` — optional query `status` (`PENDING`, `FLAGGED`, `APPROVED`).  
- **GET** `/api/invoices/{id}`  

### Gatekeeper HTTP (Streamlit alternative to STOMP)

For UIs that cannot use WebSockets, approve/reject via REST (same effect as STOMP):

- **GET** `/api/gatekeeper/pending-actions` — list pending actions (from Redis).  
- **POST** `/api/gatekeeper/resolve` — body: `{ "actionId": "<uuid>", "approved": true|false, "reason": "optional" }`.  

The Python agent still uses **POST** `/api/gatekeeper/execute` and blocks until **resolve** (or STOMP decision) completes the action.

### Frontend (STOMP)

- **WebSocket endpoint:** `ws://localhost:8080/ws` (STOMP over WebSocket).
- **Subscribe:** ` /topic/gatekeeper/pending-actions` — receive pending actions (JSON with `actionId`, `actionType`, `payload`, `createdAt`, `source`).
- **Send decision:** destination **`/app/gatekeeper/decision`**, payload:
  ```json
  { "actionId": "<uuid>", "approved": true, "reason": "optional" }
  ```

### Configuration

- **Redis:** `REDIS_HOST`, `REDIS_PORT`, `REDIS_PASSWORD` (default: `localhost:6379`, no password). Used to store pending action state.

### Supported write actions

- **`UPDATE_INVOICE_STATUS`** — `payload`: `{ "invoiceId": number, "status": "PENDING"|"FLAGGED"|"APPROVED" }`.

To add more sensitive actions, extend `WriteActionType` and `GatekeeperService.executeAction()`.
