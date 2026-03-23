package com.aegis.gatekeeper;

/**
 * Sensitive write actions that require frontend approval via the Gatekeeper.
 */
public enum WriteActionType {
    UPDATE_INVOICE_STATUS
    // Extend with: CREATE_INVOICE, UPDATE_VENDOR, etc.
}
