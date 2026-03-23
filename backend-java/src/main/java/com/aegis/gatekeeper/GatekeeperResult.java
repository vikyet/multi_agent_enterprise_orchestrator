package com.aegis.gatekeeper;

/**
 * Result returned to the Python agent after the Gatekeeper releases execution.
 */
public record GatekeeperResult(
        String actionId,
        boolean approved,
        String message,
        Object result
) {
    public static GatekeeperResult approved(String actionId, String message, Object result) {
        return new GatekeeperResult(actionId, true, message, result);
    }

    public static GatekeeperResult rejected(String actionId, String message) {
        return new GatekeeperResult(actionId, false, message, null);
    }

    public static GatekeeperResult error(String actionId, String message) {
        return new GatekeeperResult(actionId, false, "Error: " + message, null);
    }
}
