package com.aegis.gatekeeper;

import com.aegis.entity.Invoice;
import com.aegis.repository.InvoiceRepository;
import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.messaging.simp.SimpMessagingTemplate;
import org.springframework.stereotype.Service;
import org.springframework.web.context.request.async.DeferredResult;

import java.time.Duration;
import java.time.Instant;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;

/**
 * Gatekeeper service: intercepts sensitive write actions from the Python agent,
 * stores them in Redis, and blocks until the frontend sends a STOMP decision.
 * On approval, executes the action and releases the result to the agent.
 */
@Service
public class GatekeeperService {

    private static final Logger log = LoggerFactory.getLogger(GatekeeperService.class);
    private static final String REDIS_KEY_PREFIX = "gatekeeper:pending:";
    private static final Duration PENDING_TTL = Duration.ofMinutes(10);
    private static final long DEFERRED_TIMEOUT_MS = Duration.ofMinutes(5).toMillis();

    private final RedisPendingActionStore pendingActionStore;
    private final InvoiceRepository invoiceRepository;
    private final ObjectMapper objectMapper;
    private final SimpMessagingTemplate messagingTemplate;

    /** In-memory map: actionId -> DeferredResult to complete when frontend sends decision. */
    private final Map<String, DeferredResult<GatekeeperResult>> pendingResults = new ConcurrentHashMap<>();

    public GatekeeperService(RedisPendingActionStore pendingActionStore,
                             InvoiceRepository invoiceRepository,
                             ObjectMapper objectMapper,
                             SimpMessagingTemplate messagingTemplate) {
        this.pendingActionStore = pendingActionStore;
        this.invoiceRepository = invoiceRepository;
        this.objectMapper = objectMapper;
        this.messagingTemplate = messagingTemplate;
    }

    /**
     * Pending actions for HTTP UI (Streamlit) — same data as STOMP broadcast.
     */
    public List<Map<String, Object>> listPendingActions() {
        return pendingActionStore.listPending();
    }

    /**
     * Submit a write action. State is stored in Redis, and the returned DeferredResult
     * will be set when the frontend sends an approve/reject via STOMP.
     */
    public DeferredResult<GatekeeperResult> submitWriteAction(WriteActionRequest request, String source) {
        String actionId = UUID.randomUUID().toString();
        Instant now = Instant.now();
        PendingAction pending = new PendingAction(
                actionId,
                request.actionType(),
                request.payload(),
                now,
                source != null ? source : "agent"
        );

        pendingActionStore.save(pending, PENDING_TTL);
        log.info("Gatekeeper: pending action stored actionId={} type={}", actionId, request.actionType());

        DeferredResult<GatekeeperResult> deferred = new DeferredResult<>(DEFERRED_TIMEOUT_MS);
        deferred.onTimeout(() -> {
            pendingResults.remove(actionId);
            pendingActionStore.delete(actionId);
            deferred.setResult(GatekeeperResult.error(actionId, "Timeout waiting for frontend decision"));
            log.warn("Gatekeeper: timeout for actionId={}", actionId);
        });
        deferred.onError(ex -> {
            pendingResults.remove(actionId);
            deferred.setResult(GatekeeperResult.error(actionId, ex.getMessage()));
        });

        pendingResults.put(actionId, deferred);

        // Notify frontend so it can show the pending action and send a decision
        try {
            String payloadJson = objectMapper.writeValueAsString(Map.of(
                    "actionId", actionId,
                    "actionType", request.actionType().name(),
                    "payload", request.payload(),
                    "createdAt", now.toString(),
                    "source", pending.source()
            ));
            messagingTemplate.convertAndSend("/topic/gatekeeper/pending-actions", payloadJson);
        } catch (JsonProcessingException e) {
            log.warn("Failed to serialize pending action for WebSocket", e);
            messagingTemplate.convertAndSend("/topic/gatekeeper/pending-actions",
                    Map.of("actionId", actionId, "actionType", request.actionType().name(), "payload", request.payload()));
        }

        return deferred;
    }

    /**
     * Called when the frontend sends a STOMP message to approve or reject a pending action.
     * Executes the action if approved, then releases the result to the waiting agent.
     */
    public void onDecision(GatekeeperDecisionRequest decision) {
        String actionId = decision.actionId();
        DeferredResult<GatekeeperResult> deferred = pendingResults.remove(actionId);
        Optional<PendingAction> pendingOpt = pendingActionStore.findById(actionId);
        pendingActionStore.delete(actionId);

        if (deferred == null) {
            log.warn("Gatekeeper: no pending result for actionId={} (already completed or timeout)", actionId);
            return;
        }

        if (pendingOpt.isEmpty()) {
            deferred.setResult(GatekeeperResult.error(actionId, "Pending action not found or expired"));
            return;
        }

        PendingAction pending = pendingOpt.get();

        if (!decision.approved()) {
            deferred.setResult(GatekeeperResult.rejected(actionId,
                    decision.reason() != null ? decision.reason() : "Rejected by user"));
            return;
        }

        try {
            Object result = executeAction(pending);
            deferred.setResult(GatekeeperResult.approved(actionId, "Action completed", result));
        } catch (Exception e) {
            log.error("Gatekeeper: execution failed for actionId={}", actionId, e);
            deferred.setResult(GatekeeperResult.error(actionId, e.getMessage()));
        }
    }

    private Object executeAction(PendingAction pending) {
        return switch (pending.actionType()) {
            case UPDATE_INVOICE_STATUS -> executeUpdateInvoiceStatus(pending.payload());
        };
    }

    private Object executeUpdateInvoiceStatus(Map<String, Object> payload) {
        Object idObj = payload.get(WriteActionRequest.INVOICE_ID);
        Object statusObj = payload.get(WriteActionRequest.STATUS);
        if (idObj == null || statusObj == null) {
            throw new IllegalArgumentException("payload must contain invoiceId and status");
        }
        long invoiceId = idObj instanceof Number n ? n.longValue() : Long.parseLong(idObj.toString());
        String statusStr = statusObj.toString().toUpperCase();
        Invoice.InvoiceStatus status = Invoice.InvoiceStatus.valueOf(statusStr);

        Invoice invoice = invoiceRepository.findById(invoiceId)
                .orElseThrow(() -> new IllegalArgumentException("Invoice not found: " + invoiceId));
        invoice.setStatus(status);
        invoice.setUpdatedAt(Instant.now());
        invoice = invoiceRepository.save(invoice);
        return Map.of("invoiceId", invoice.getId(), "status", invoice.getStatus().name());
    }
}
