package com.aegis.gatekeeper;

import java.time.Instant;
import java.util.Map;

/**
 * Pending write action held in Redis until the frontend sends a decision via STOMP.
 */
public record PendingAction(
        String actionId,
        WriteActionType actionType,
        Map<String, Object> payload,
        Instant createdAt,
        String source
) {}
