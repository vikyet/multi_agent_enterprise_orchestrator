-- Aegis AI-agent auditing system: MySQL schema
-- Run with: mysql -u root -p < schema.sql (after creating database)

SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;

-- ---------------------------------------------------------------------------
-- Table: vendors
-- ---------------------------------------------------------------------------
DROP TABLE IF EXISTS `audit_logs`;
DROP TABLE IF EXISTS `invoices`;
DROP TABLE IF EXISTS `vendors`;

CREATE TABLE `vendors` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `name` VARCHAR(255) NOT NULL,
  `category` VARCHAR(64) NOT NULL COMMENT 'e.g. Cloud, Hardware, Staffing',
  `contract_start_date` DATE NOT NULL,
  `metadata` JSON DEFAULT NULL COMMENT 'Unstructured terms and contract details',
  `created_at` TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_vendors_category` (`category`),
  KEY `idx_vendors_contract_start` (`contract_start_date`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ---------------------------------------------------------------------------
-- Table: invoices
-- ---------------------------------------------------------------------------
CREATE TABLE `invoices` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `vendor_id` BIGINT UNSIGNED NOT NULL,
  `amount` DECIMAL(19, 2) NOT NULL,
  `currency` VARCHAR(3) NOT NULL DEFAULT 'USD',
  `billing_date` DATE NOT NULL,
  `status` ENUM('PENDING', 'FLAGGED', 'APPROVED') NOT NULL DEFAULT 'PENDING',
  `description` VARCHAR(500) DEFAULT NULL,
  `created_at` TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_invoices_vendor_id` (`vendor_id`),
  KEY `idx_invoices_billing_date` (`billing_date`),
  KEY `idx_invoices_status` (`status`),
  CONSTRAINT `fk_invoices_vendor` FOREIGN KEY (`vendor_id`) REFERENCES `vendors` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ---------------------------------------------------------------------------
-- Table: audit_logs (AI decisions)
-- ---------------------------------------------------------------------------
CREATE TABLE `audit_logs` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `invoice_id` BIGINT UNSIGNED NOT NULL,
  `agent_name` VARCHAR(128) NOT NULL,
  `confidence_score` DECIMAL(5, 4) NOT NULL COMMENT '0.0000 to 1.0000',
  `reasoning_summary` TEXT NOT NULL,
  `human_approved` TINYINT(1) NOT NULL DEFAULT 0,
  `created_at` TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_audit_logs_invoice_id` (`invoice_id`),
  KEY `idx_audit_logs_agent_name` (`agent_name`),
  KEY `idx_audit_logs_human_approved` (`human_approved`),
  CONSTRAINT `fk_audit_logs_invoice` FOREIGN KEY (`invoice_id`) REFERENCES `invoices` (`id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

SET FOREIGN_KEY_CHECKS = 1;
