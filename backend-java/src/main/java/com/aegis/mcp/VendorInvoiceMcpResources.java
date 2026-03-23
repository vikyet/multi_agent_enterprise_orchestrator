package com.aegis.mcp;

import com.aegis.entity.Invoice;
import com.aegis.entity.Vendor;
import com.aegis.repository.InvoiceRepository;
import com.aegis.repository.VendorRepository;
import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import io.modelcontextprotocol.server.McpServerFeatures;
import io.modelcontextprotocol.server.McpSyncServerExchange;
import io.modelcontextprotocol.spec.McpSchema;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

import java.util.List;
import java.util.Optional;

/**
 * MCP Resources exposing Vendor and Invoices as readable resources by URI.
 * Resources are accessible at vendor://{id} and invoice://{id} via the MCP Streamable HTTP endpoint.
 */
@Configuration
public class VendorInvoiceMcpResources {

    private static final String VENDOR_URI_PREFIX = "vendor://";
    private static final String INVOICE_URI_PREFIX = "invoice://";
    private static final String APPLICATION_JSON = "application/json";

    @Bean
    public List<McpServerFeatures.SyncResourceSpecification> vendorInvoiceResources(
            VendorRepository vendorRepository,
            InvoiceRepository invoiceRepository,
            ObjectMapper objectMapper) {

        var vendorResource = new McpSchema.Resource(
                VENDOR_URI_PREFIX + "{id}",
                "Vendor",
                "Vendor by ID",
                "Vendor record from the database (JSON). Use vendor://<id> to read.",
                APPLICATION_JSON,
                null,
                null
        );

        var invoiceResource = new McpSchema.Resource(
                INVOICE_URI_PREFIX + "{id}",
                "Invoice",
                "Invoice by ID",
                "Invoice record from the database (JSON). Use invoice://<id> to read.",
                APPLICATION_JSON,
                null,
                null
        );

        var vendorSpec = new McpServerFeatures.SyncResourceSpecification(vendorResource,
                (McpSyncServerExchange exchange, McpSchema.ReadResourceRequest request) -> {
                    String uri = request.uri();
                    String idStr = uri.startsWith(VENDOR_URI_PREFIX) ? uri.substring(VENDOR_URI_PREFIX.length()) : "";
                    try {
                        Long id = Long.parseLong(idStr.trim());
                        Optional<Vendor> vendor = vendorRepository.findById(id);
                        String json = vendor
                                .map(v -> serializeVendor(v, objectMapper))
                                .orElse("{\"error\":\"Vendor not found\",\"id\":" + id + "}");
                        return new McpSchema.ReadResourceResult(List.of(
                                new McpSchema.TextResourceContents(uri, APPLICATION_JSON, json)));
                    } catch (NumberFormatException e) {
                        return new McpSchema.ReadResourceResult(List.of(
                                new McpSchema.TextResourceContents(uri, APPLICATION_JSON,
                                        "{\"error\":\"Invalid vendor ID: " + idStr + "\"}")));
                    }
                });

        var invoiceSpec = new McpServerFeatures.SyncResourceSpecification(invoiceResource,
                (McpSyncServerExchange exchange, McpSchema.ReadResourceRequest request) -> {
                    String uri = request.uri();
                    String idStr = uri.startsWith(INVOICE_URI_PREFIX) ? uri.substring(INVOICE_URI_PREFIX.length()) : "";
                    try {
                        Long id = Long.parseLong(idStr.trim());
                        Optional<Invoice> invoice = invoiceRepository.findById(id);
                        String json = invoice
                                .map(i -> serializeInvoice(i, objectMapper))
                                .orElse("{\"error\":\"Invoice not found\",\"id\":" + id + "}");
                        return new McpSchema.ReadResourceResult(List.of(
                                new McpSchema.TextResourceContents(uri, APPLICATION_JSON, json)));
                    } catch (NumberFormatException e) {
                        return new McpSchema.ReadResourceResult(List.of(
                                new McpSchema.TextResourceContents(uri, APPLICATION_JSON,
                                        "{\"error\":\"Invalid invoice ID: " + idStr + "\"}")));
                    }
                });

        return List.of(vendorSpec, invoiceSpec);
    }

    private static String serializeVendor(Vendor v, ObjectMapper objectMapper) {
        try {
            VendorInvoiceMcpTools.VendorDto dto = new VendorInvoiceMcpTools.VendorDto(
                    v.getId(), v.getName(), v.getCategory(), v.getContractStartDate() != null ? v.getContractStartDate().toString() : null,
                    v.getMetadata(),
                    v.getCreatedAt() != null ? v.getCreatedAt().toString() : null,
                    v.getUpdatedAt() != null ? v.getUpdatedAt().toString() : null);
            return objectMapper.writeValueAsString(dto);
        } catch (JsonProcessingException e) {
            throw new RuntimeException("Failed to serialize vendor", e);
        }
    }

    private static String serializeInvoice(Invoice i, ObjectMapper objectMapper) {
        try {
            VendorInvoiceMcpTools.InvoiceDto dto = new VendorInvoiceMcpTools.InvoiceDto(
                    i.getId(), i.getVendorId(), i.getAmount() != null ? i.getAmount().toString() : null,
                    i.getCurrency(), i.getBillingDate() != null ? i.getBillingDate().toString() : null,
                    i.getStatus() != null ? i.getStatus().name() : null, i.getDescription(),
                    i.getCreatedAt() != null ? i.getCreatedAt().toString() : null,
                    i.getUpdatedAt() != null ? i.getUpdatedAt().toString() : null);
            return objectMapper.writeValueAsString(dto);
        } catch (JsonProcessingException e) {
            throw new RuntimeException("Failed to serialize invoice", e);
        }
    }
}
