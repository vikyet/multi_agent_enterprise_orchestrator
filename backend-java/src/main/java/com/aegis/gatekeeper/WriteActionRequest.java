package com.aegis.gatekeeper;

import jakarta.validation.constraints.NotNull;
import java.util.Map;

/**
 * Request from the Python agent to perform a sensitive write action.
 * The Gatekeeper will hold it in Redis until the frontend approves via STOMP.
 */
public record WriteActionRequest(
        @NotNull WriteActionType actionType,
        @NotNull Map<String, Object> payload
) {
    public static final String INVOICE_ID = "invoiceId";
    public static final String STATUS = "status";
}
