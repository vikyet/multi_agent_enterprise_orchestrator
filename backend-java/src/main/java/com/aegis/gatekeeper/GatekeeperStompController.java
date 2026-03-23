package com.aegis.gatekeeper;

import jakarta.validation.Valid;
import org.springframework.messaging.handler.annotation.MessageMapping;
import org.springframework.messaging.handler.annotation.Payload;
import org.springframework.stereotype.Controller;

/**
 * STOMP controller for the frontend. Receive approve/reject decisions here;
 * the Gatekeeper will then execute (or reject) and release the result to the waiting agent.
 */
@Controller
public class GatekeeperStompController {

    private final GatekeeperService gatekeeperService;

    public GatekeeperStompController(GatekeeperService gatekeeperService) {
        this.gatekeeperService = gatekeeperService;
    }

    /**
     * Frontend sends a decision to this destination.
     * Destination: /app/gatekeeper/decision (STOMP send).
     * Payload: { "actionId": "...", "approved": true|false, "reason": "optional" }
     */
    @MessageMapping("/gatekeeper/decision")
    public void decision(@Valid @Payload GatekeeperDecisionRequest decision) {
        gatekeeperService.onDecision(decision);
    }
}
