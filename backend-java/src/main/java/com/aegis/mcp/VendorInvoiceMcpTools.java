package com.aegis.mcp;

import com.aegis.entity.Invoice;
import com.aegis.entity.Vendor;
import com.aegis.repository.InvoiceRepository;
import com.aegis.repository.VendorRepository;
import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springaicommunity.mcp.annotation.McpTool;
import org.springaicommunity.mcp.annotation.McpToolParam;
import org.springframework.stereotype.Component;

import java.util.List;
import java.util.Optional;
import java.util.stream.Collectors;

/**
 * MCP Tools exposing Vendor and Invoices data for external AI agents.
 * Tools are discoverable and invokable via the MCP Streamable HTTP endpoint.
 */
@Component
public class VendorInvoiceMcpTools {

    private final VendorRepository vendorRepository;
    private final InvoiceRepository invoiceRepository;
    private final ObjectMapper objectMapper;

    public VendorInvoiceMcpTools(VendorRepository vendorRepository,
                                 InvoiceRepository invoiceRepository,
                                 ObjectMapper objectMapper) {
        this.vendorRepository = vendorRepository;
        this.invoiceRepository = invoiceRepository;
        this.objectMapper = objectMapper;
    }

    @McpTool(name = "get_vendor", description = "Get a single vendor by ID. Returns vendor details as JSON.")
    public String getVendor(@McpToolParam(description = "Vendor ID", required = true) Long vendorId) {
        Optional<Vendor> vendor = vendorRepository.findById(vendorId);
        return vendor.map(this::toVendorJson).orElse("{\"error\":\"Vendor not found for id: " + vendorId + "\"}");
    }

    @McpTool(name = "list_vendors", description = "List all vendors. Optionally filter by name (partial match).")
    public String listVendors(@McpToolParam(description = "Optional name filter (partial match)", required = false) String nameFilter) {
        List<Vendor> vendors = nameFilter == null || nameFilter.isBlank()
                ? vendorRepository.findAll()
                : vendorRepository.findByNameContainingIgnoreCase(nameFilter.trim());
        return toJsonList(vendors.stream().map(this::toVendorDto).collect(Collectors.toList()));
    }

    @McpTool(name = "get_invoice", description = "Get a single invoice by ID. Returns invoice details as JSON.")
    public String getInvoice(@McpToolParam(description = "Invoice ID", required = true) Long invoiceId) {
        Optional<Invoice> invoice = invoiceRepository.findById(invoiceId);
        return invoice.map(this::toInvoiceJson).orElse("{\"error\":\"Invoice not found for id: " + invoiceId + "\"}");
    }

    @McpTool(name = "list_invoices", description = "List invoices. Optionally filter by status (PENDING, FLAGGED, APPROVED).")
    public String listInvoices(@McpToolParam(description = "Optional status filter", required = false) String status) {
        List<Invoice> invoices;
        if (status != null && !status.isBlank()) {
            try {
                Invoice.InvoiceStatus s = Invoice.InvoiceStatus.valueOf(status.trim().toUpperCase());
                invoices = invoiceRepository.findByStatus(s);
            } catch (IllegalArgumentException e) {
                return "{\"error\":\"Invalid status. Use one of: PENDING, FLAGGED, APPROVED\"}";
            }
        } else {
            invoices = invoiceRepository.findAll();
        }
        return toJsonList(invoices.stream().map(this::toInvoiceDto).collect(Collectors.toList()));
    }

    @McpTool(name = "get_invoices_by_vendor", description = "List all invoices for a given vendor ID.")
    public String getInvoicesByVendor(@McpToolParam(description = "Vendor ID", required = true) Long vendorId) {
        List<Invoice> invoices = invoiceRepository.findByVendorId(vendorId);
        return toJsonList(invoices.stream().map(this::toInvoiceDto).collect(Collectors.toList()));
    }

    private String toVendorJson(Vendor v) {
        try {
            return objectMapper.writeValueAsString(toVendorDto(v));
        } catch (JsonProcessingException e) {
            throw new RuntimeException("Failed to serialize vendor", e);
        }
    }

    private String toInvoiceJson(Invoice i) {
        try {
            return objectMapper.writeValueAsString(toInvoiceDto(i));
        } catch (JsonProcessingException e) {
            throw new RuntimeException("Failed to serialize invoice", e);
        }
    }

    private VendorDto toVendorDto(Vendor v) {
        return new VendorDto(v.getId(), v.getName(), v.getCategory(), v.getContractStartDate() != null ? v.getContractStartDate().toString() : null,
                v.getMetadata(),
                v.getCreatedAt() != null ? v.getCreatedAt().toString() : null,
                v.getUpdatedAt() != null ? v.getUpdatedAt().toString() : null);
    }

    private InvoiceDto toInvoiceDto(Invoice i) {
        return new InvoiceDto(i.getId(), i.getVendorId(), i.getAmount() != null ? i.getAmount().toString() : null,
                i.getCurrency(), i.getBillingDate() != null ? i.getBillingDate().toString() : null,
                i.getStatus() != null ? i.getStatus().name() : null, i.getDescription(),
                i.getCreatedAt() != null ? i.getCreatedAt().toString() : null,
                i.getUpdatedAt() != null ? i.getUpdatedAt().toString() : null);
    }

    private String toJsonList(List<?> list) {
        try {
            return objectMapper.writeValueAsString(list);
        } catch (JsonProcessingException e) {
            throw new RuntimeException("Failed to serialize list", e);
        }
    }

    public record VendorDto(Long id, String name, String category, String contractStartDate, String metadata,
                            String createdAt, String updatedAt) {}

    public record InvoiceDto(Long id, Long vendorId, String amount, String currency, String billingDate,
                             String status, String description, String createdAt, String updatedAt) {}
}
