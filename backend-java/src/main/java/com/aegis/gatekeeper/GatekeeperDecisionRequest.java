package com.aegis.gatekeeper;

import jakarta.validation.constraints.NotNull;

/**
 * STOMP message from the frontend to approve or reject a pending write action.
 */
public record GatekeeperDecisionRequest(
        @NotNull String actionId,
        boolean approved,
        String reason
) {}
