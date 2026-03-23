package com.aegis.gatekeeper;

import jakarta.validation.Valid;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.context.request.async.DeferredResult;

import java.util.List;
import java.util.Map;

/**
 * REST controller for the Python agent. Submit sensitive write actions here;
 * the request is held until the frontend sends a decision via STOMP.
 */
@RestController
@RequestMapping("/api/gatekeeper")
@CrossOrigin(originPatterns = "*")
public class GatekeeperAgentController {

    private final GatekeeperService gatekeeperService;

    public GatekeeperAgentController(GatekeeperService gatekeeperService) {
        this.gatekeeperService = gatekeeperService;
    }

    /**
     * Submit a write action. Blocks until the frontend approves or rejects via WebSocket (STOMP).
     * Returns the result of the action (or rejection/error) when the Gatekeeper releases.
     */
    @PostMapping(value = "/execute", consumes = MediaType.APPLICATION_JSON_VALUE, produces = MediaType.APPLICATION_JSON_VALUE)
    public DeferredResult<GatekeeperResult> execute(@Valid @RequestBody WriteActionRequest request,
                                                    @RequestHeader(value = "X-Agent-Source", required = false) String source) {
        DeferredResult<GatekeeperResult> deferred = gatekeeperService.submitWriteAction(request, source);
        return deferred;
    }

    /**
     * List pending write actions (Redis). Used by Streamlit / HTTP clients to show what needs approval.
     */
    @GetMapping(value = "/pending-actions", produces = MediaType.APPLICATION_JSON_VALUE)
    public List<Map<String, Object>> pendingActions() {
        return gatekeeperService.listPendingActions();
    }

    /**
     * Approve or reject a pending action (same effect as STOMP /app/gatekeeper/decision).
     * Enables Streamlit and other HTTP clients to complete the Gatekeeper without WebSockets.
     */
    @PostMapping(value = "/resolve", consumes = MediaType.APPLICATION_JSON_VALUE)
    public ResponseEntity<Void> resolve(@Valid @RequestBody GatekeeperDecisionRequest decision) {
        gatekeeperService.onDecision(decision);
        return ResponseEntity.ok().build();
    }
}
