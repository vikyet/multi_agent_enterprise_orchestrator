package com.aegis.repository;

import com.aegis.entity.AuditLog;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;

public interface AuditLogRepository extends JpaRepository<AuditLog, Long> {

    List<AuditLog> findByInvoiceId(Long invoiceId);

    List<AuditLog> findByAgentName(String agentName);
}
