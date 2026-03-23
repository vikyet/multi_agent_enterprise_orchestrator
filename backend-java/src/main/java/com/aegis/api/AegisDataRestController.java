package com.aegis.api;

import com.aegis.entity.Invoice;
import com.aegis.entity.Vendor;
import com.aegis.repository.InvoiceRepository;
import com.aegis.repository.VendorRepository;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

/**
 * Read-only REST API for vendors and invoices (mirrors MCP tools for Streamlit / HTTP clients).
 */
@RestController
@RequestMapping("/api")
@CrossOrigin(originPatterns = "*")
public class AegisDataRestController {

    private final VendorRepository vendorRepository;
    private final InvoiceRepository invoiceRepository;

    public AegisDataRestController(VendorRepository vendorRepository, InvoiceRepository invoiceRepository) {
        this.vendorRepository = vendorRepository;
        this.invoiceRepository = invoiceRepository;
    }

    @GetMapping("/vendors")
    public List<VendorResponse> listVendors(@RequestParam(required = false) String nameFilter) {
        List<Vendor> vendors = nameFilter == null || nameFilter.isBlank()
                ? vendorRepository.findAll()
                : vendorRepository.findByNameContainingIgnoreCase(nameFilter.trim());
        return vendors.stream().map(VendorResponse::from).collect(Collectors.toList());
    }

    @GetMapping("/vendors/{id}")
    public ResponseEntity<VendorResponse> getVendor(@PathVariable Long id) {
        return vendorRepository.findById(id)
                .map(v -> ResponseEntity.ok(VendorResponse.from(v)))
                .orElse(ResponseEntity.notFound().build());
    }

    @GetMapping("/invoices")
    public ResponseEntity<?> listInvoices(@RequestParam(required = false) String status) {
        List<Invoice> invoices;
        if (status != null && !status.isBlank()) {
            try {
                Invoice.InvoiceStatus s = Invoice.InvoiceStatus.valueOf(status.trim().toUpperCase());
                invoices = invoiceRepository.findByStatus(s);
            } catch (IllegalArgumentException e) {
                return ResponseEntity.badRequest()
                        .body(Map.of("error", "Invalid status. Use one of: PENDING, FLAGGED, APPROVED"));
            }
        } else {
            invoices = invoiceRepository.findAll();
        }
        List<InvoiceResponse> body = invoices.stream().map(InvoiceResponse::from).collect(Collectors.toList());
        return ResponseEntity.ok(body);
    }

    @GetMapping("/invoices/{id}")
    public ResponseEntity<InvoiceResponse> getInvoice(@PathVariable Long id) {
        return invoiceRepository.findById(id)
                .map(i -> ResponseEntity.ok(InvoiceResponse.from(i)))
                .orElse(ResponseEntity.notFound().build());
    }

    public record VendorResponse(
            Long id,
            String name,
            String category,
            String contractStartDate,
            String metadata,
            String createdAt,
            String updatedAt
    ) {
        static VendorResponse from(Vendor v) {
            return new VendorResponse(
                    v.getId(),
                    v.getName(),
                    v.getCategory(),
                    v.getContractStartDate() != null ? v.getContractStartDate().toString() : null,
                    v.getMetadata(),
                    v.getCreatedAt() != null ? v.getCreatedAt().toString() : null,
                    v.getUpdatedAt() != null ? v.getUpdatedAt().toString() : null
            );
        }
    }

    public record InvoiceResponse(
            Long id,
            Long vendorId,
            String amount,
            String currency,
            String billingDate,
            String status,
            String description,
            String createdAt,
            String updatedAt
    ) {
        static InvoiceResponse from(Invoice i) {
            return new InvoiceResponse(
                    i.getId(),
                    i.getVendorId(),
                    i.getAmount() != null ? i.getAmount().toPlainString() : null,
                    i.getCurrency(),
                    i.getBillingDate() != null ? i.getBillingDate().toString() : null,
                    i.getStatus() != null ? i.getStatus().name() : null,
                    i.getDescription(),
                    i.getCreatedAt() != null ? i.getCreatedAt().toString() : null,
                    i.getUpdatedAt() != null ? i.getUpdatedAt().toString() : null
            );
        }
    }
}
