package com.aegis.repository;

import com.aegis.entity.Invoice;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;

public interface InvoiceRepository extends JpaRepository<Invoice, Long> {

    List<Invoice> findByVendorId(Long vendorId);

    List<Invoice> findByStatus(Invoice.InvoiceStatus status);
}
