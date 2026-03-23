# Aegis auditing database (MySQL)

Schema and seed data for the AI-agent auditing system. **Synced with backend-java JPA entities** (`com.aegis.entity.Vendor`, `Invoice`, `AuditLog`).

## Tables

| Table        | Description |
|-------------|-------------|
| **vendors** | id, name, category (Cloud/Hardware/Staffing), contract_start_date, metadata (JSON) |
| **invoices**| id, vendor_id, amount, currency, billing_date, status (PENDING/FLAGGED/APPROVED) |
| **audit_logs** | id, invoice_id, agent_name, confidence_score, reasoning_summary, human_approved |

## Anomalies in seed data

Several invoices are seeded with **~40% price spikes** vs their vendor baseline so the agent can detect them:

- **Invoice 3** (CloudCorp): 2835 vs ~2000 baseline  
- **Invoice 7** (ServerStack): 7200 vs ~5100  
- **Invoice 19** (CloudNine): 1135 vs ~805  
- **Invoice 21** (DataCenter Pro): 21200 vs ~15000  
- **Invoice 35** (SecureCloud): 4920 vs ~3500  
- **Invoice 38** (OfficeGear): 3100 vs ~2200  
- **Invoice 41** (Contractors Plus): 13250 vs ~9500  

## Setup

Create a database, then run schema and data:

```bash
mysql -u root -p -e "CREATE DATABASE IF NOT EXISTS aegis_audit CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
mysql -u root -p aegis_audit < sql/schema.sql
mysql -u root -p aegis_audit < sql/data.sql
```

Or from repo root with a single DB name:

```bash
export DB_NAME=aegis_audit
mysql -u root -p -e "CREATE DATABASE IF NOT EXISTS $DB_NAME CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
mysql -u root -p $DB_NAME < sql/schema.sql
mysql -u root -p $DB_NAME < sql/data.sql
```
