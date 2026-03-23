-- Aegis AI-agent auditing system: mock data
-- Run after schema.sql: mysql -u root -p your_database < data.sql
-- Includes 10 vendors, 50 invoices (with anomalies for agent detection), and sample audit_logs

SET NAMES utf8mb4;

-- ---------------------------------------------------------------------------
-- Vendors (10)
-- ---------------------------------------------------------------------------
INSERT INTO `vendors` (`id`, `name`, `category`, `contract_start_date`, `metadata`) VALUES
(1, 'CloudCorp', 'Cloud', '2023-01-15', '{"tier": "enterprise", "sla": "99.9%", "region": "us-east"}'),
(2, 'ServerStack', 'Hardware', '2022-06-01', '{"warranty_years": 3, "support_level": "premium"}'),
(3, 'TechStaff Inc', 'Staffing', '2023-03-10', '{"rate_type": "hourly", "max_hours_per_month": 160}'),
(4, 'CloudNine', 'Cloud', '2022-11-01', '{"tier": "standard", "backup_retention_days": 30}'),
(5, 'DataCenter Pro', 'Hardware', '2021-09-01', '{"asset_type": "servers", "refresh_cycle_months": 36}'),
(6, 'DevTeam Solutions', 'Staffing', '2023-05-01', '{"skill_set": "fullstack", "contract_type": "T&M"}'),
(7, 'SecureCloud', 'Cloud', '2022-08-15', '{"compliance": ["SOC2", "HIPAA"], "encryption": "AES-256"}'),
(8, 'OfficeGear', 'Hardware', '2023-02-01', '{"category": "workstations", "lease_option": true}'),
(9, 'Contractors Plus', 'Staffing', '2022-04-01', '{"specialization": "devops", "offshore_ok": true}'),
(10, 'API Gateway Co', 'Cloud', '2023-07-01', '{"product": "api_management", "rate_limit": "10k/sec"}');

-- ---------------------------------------------------------------------------
-- Invoices (50) — 5 per vendor. Some rows are anomalies (~40% spike vs baseline).
-- ANOMALIES: vendor 1 inv #3; vendor 2 inv #2; vendor 4 inv #4; vendor 5 inv #1; vendor 7 inv #5; vendor 8 inv #3; vendor 9 inv #2
-- ---------------------------------------------------------------------------
INSERT INTO `invoices` (`id`, `vendor_id`, `amount`, `currency`, `billing_date`, `status`, `description`) VALUES
-- Vendor 1 CloudCorp (baseline ~2000, anomaly 2800 = +40%)
(1, 1, 1950.00, 'USD', '2024-01-15', 'APPROVED', 'Monthly cloud hosting Jan'),
(2, 1, 2020.00, 'USD', '2024-02-15', 'APPROVED', 'Monthly cloud hosting Feb'),
(3, 1, 2835.00, 'USD', '2024-03-15', 'FLAGGED', 'Monthly cloud hosting Mar'),  -- ANOMALY +40%
(4, 1, 1980.00, 'USD', '2024-04-15', 'PENDING', 'Monthly cloud hosting Apr'),
(5, 1, 2010.00, 'USD', '2024-05-15', 'PENDING', 'Monthly cloud hosting May'),
-- Vendor 2 ServerStack (baseline ~5000, anomaly 7000 = +40%)
(6, 2, 5100.00, 'USD', '2024-01-10', 'APPROVED', 'Hardware maintenance'),
(7, 2, 7200.00, 'USD', '2024-02-10', 'FLAGGED', 'Hardware maintenance Feb'),   -- ANOMALY +41%
(8, 2, 4950.00, 'USD', '2024-03-10', 'APPROVED', 'Hardware maintenance Mar'),
(9, 2, 5200.00, 'USD', '2024-04-10', 'PENDING', 'Hardware maintenance Apr'),
(10, 2, 5050.00, 'USD', '2024-05-10', 'PENDING', 'Hardware maintenance May'),
-- Vendor 3 TechStaff (baseline ~12000)
(11, 3, 11800.00, 'USD', '2024-01-05', 'APPROVED', 'Staffing Jan'),
(12, 3, 12200.00, 'USD', '2024-02-05', 'APPROVED', 'Staffing Feb'),
(13, 3, 11900.00, 'USD', '2024-03-05', 'APPROVED', 'Staffing Mar'),
(14, 3, 12100.00, 'USD', '2024-04-05', 'PENDING', 'Staffing Apr'),
(15, 3, 12050.00, 'USD', '2024-05-05', 'PENDING', 'Staffing May'),
-- Vendor 4 CloudNine (baseline ~800, anomaly 1120 = +40%)
(16, 4, 790.00, 'USD', '2024-01-20', 'APPROVED', 'Cloud storage & compute'),
(17, 4, 810.00, 'USD', '2024-02-20', 'APPROVED', 'Cloud storage & compute'),
(18, 4, 805.00, 'USD', '2024-03-20', 'APPROVED', 'Cloud storage & compute'),
(19, 4, 1135.00, 'USD', '2024-04-20', 'FLAGGED', 'Cloud storage & compute Apr'), -- ANOMALY +41%
(20, 4, 798.00, 'USD', '2024-05-20', 'PENDING', 'Cloud storage & compute May'),
-- Vendor 5 DataCenter Pro (baseline ~15000, anomaly 21000 = +40%)
(21, 5, 21200.00, 'USD', '2024-01-01', 'FLAGGED', 'Data center colo Jan'),       -- ANOMALY +41%
(22, 5, 14800.00, 'USD', '2024-02-01', 'APPROVED', 'Data center colo Feb'),
(23, 5, 15100.00, 'USD', '2024-03-01', 'APPROVED', 'Data center colo Mar'),
(24, 5, 14950.00, 'USD', '2024-04-01', 'PENDING', 'Data center colo Apr'),
(25, 5, 15020.00, 'USD', '2024-05-01', 'PENDING', 'Data center colo May'),
-- Vendor 6 DevTeam Solutions (baseline ~18500)
(26, 6, 18400.00, 'USD', '2024-01-12', 'APPROVED', 'Development team Jan'),
(27, 6, 18600.00, 'USD', '2024-02-12', 'APPROVED', 'Development team Feb'),
(28, 6, 18550.00, 'USD', '2024-03-12', 'APPROVED', 'Development team Mar'),
(29, 6, 18700.00, 'USD', '2024-04-12', 'PENDING', 'Development team Apr'),
(30, 6, 18480.00, 'USD', '2024-05-12', 'PENDING', 'Development team May'),
-- Vendor 7 SecureCloud (baseline ~3500, anomaly 4900 = +40%)
(31, 7, 3480.00, 'USD', '2024-01-08', 'APPROVED', 'Secure cloud Jan'),
(32, 7, 3520.00, 'USD', '2024-02-08', 'APPROVED', 'Secure cloud Feb'),
(33, 7, 3490.00, 'USD', '2024-03-08', 'APPROVED', 'Secure cloud Mar'),
(34, 7, 3510.00, 'USD', '2024-04-08', 'PENDING', 'Secure cloud Apr'),
(35, 7, 4920.00, 'USD', '2024-05-08', 'FLAGGED', 'Secure cloud May'),           -- ANOMALY +40%
-- Vendor 8 OfficeGear (baseline ~2200, anomaly 3080 = +40%)
(36, 8, 2180.00, 'USD', '2024-01-25', 'APPROVED', 'Workstations Jan'),
(37, 8, 2240.00, 'USD', '2024-02-25', 'APPROVED', 'Workstations Feb'),
(38, 8, 3100.00, 'USD', '2024-03-25', 'FLAGGED', 'Workstations Mar'),           -- ANOMALY +38%
(39, 8, 2190.00, 'USD', '2024-04-25', 'PENDING', 'Workstations Apr'),
(40, 8, 2210.00, 'USD', '2024-05-25', 'PENDING', 'Workstations May'),
-- Vendor 9 Contractors Plus (baseline ~9500, anomaly 13300 = +40%)
(41, 9, 13250.00, 'USD', '2024-01-18', 'FLAGGED', 'Contractors Jan'),            -- ANOMALY +39%
(42, 9, 9450.00, 'USD', '2024-02-18', 'APPROVED', 'Contractors Feb'),
(43, 9, 9520.00, 'USD', '2024-03-18', 'APPROVED', 'Contractors Mar'),
(44, 9, 9480.00, 'USD', '2024-04-18', 'PENDING', 'Contractors Apr'),
(45, 9, 9510.00, 'USD', '2024-05-18', 'PENDING', 'Contractors May'),
-- Vendor 10 API Gateway Co (baseline ~600)
(46, 10, 590.00, 'USD', '2024-01-22', 'APPROVED', 'API management Jan'),
(47, 10, 610.00, 'USD', '2024-02-22', 'APPROVED', 'API management Feb'),
(48, 10, 598.00, 'USD', '2024-03-22', 'APPROVED', 'API management Mar'),
(49, 10, 605.00, 'USD', '2024-04-22', 'PENDING', 'API management Apr'),
(50, 10, 602.00, 'USD', '2024-05-22', 'PENDING', 'API management May');

-- ---------------------------------------------------------------------------
-- Audit logs (AI decisions) — sample entries for flagged and some approved
-- ---------------------------------------------------------------------------
INSERT INTO `audit_logs` (`invoice_id`, `agent_name`, `confidence_score`, `reasoning_summary`, `human_approved`) VALUES
(3, 'AuditorAgent', 0.9200, 'Invoice amount 2835.00 is ~40% above vendor baseline (≈2020). Possible rate change or scope creep; recommend review.', 1),
(7, 'AuditorAgent', 0.8800, 'Amount 7200 vs typical 5100. Significant spike; no contract amendment on file.', 1),
(19, 'AuditorAgent', 0.9100, 'Billing 1135 vs ~805 avg. Flag for cloud usage anomaly.', 0),
(21, 'AuditorAgent', 0.9500, 'Data center invoice 21200 vs ~15000 baseline. High confidence anomaly.', 1),
(35, 'AuditorAgent', 0.8700, 'SecureCloud May 4920 vs ~3500. Possible overage or new SKU.', 0),
(38, 'AuditorAgent', 0.8900, 'OfficeGear March 3100 vs ~2200. Hardware spike; verify PO.', 1),
(41, 'AuditorAgent', 0.9000, 'Contractors Plus Jan 13250 vs ~9500. Staffing rate or hours anomaly.', 1),
(1, 'AuditorAgent', 0.9900, 'Amount within expected range for vendor. No anomalies.', 1),
(11, 'AuditorAgent', 0.9850, 'Staffing invoice consistent with contract and prior months.', 1),
(46, 'AuditorAgent', 0.9700, 'API Gateway billing within normal band.', 1);
