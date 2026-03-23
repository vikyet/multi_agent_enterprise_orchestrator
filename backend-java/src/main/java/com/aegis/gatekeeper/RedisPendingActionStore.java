package com.aegis.gatekeeper;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.stereotype.Component;

import java.time.Duration;
import java.time.Instant;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.Set;

/**
 * Redis-backed store for pending Gatekeeper actions.
 */
@Component
public class RedisPendingActionStore {

    private static final String KEY_PREFIX = "gatekeeper:pending:";

    private final StringRedisTemplate redis;
    private final ObjectMapper objectMapper;

    public RedisPendingActionStore(StringRedisTemplate redis, ObjectMapper objectMapper) {
        this.redis = redis;
        this.objectMapper = objectMapper;
    }

    public void save(PendingAction action, Duration ttl) {
        String key = KEY_PREFIX + action.actionId();
        try {
            String json = objectMapper.writeValueAsString(new PendingActionDto(
                    action.actionId(),
                    action.actionType().name(),
                    action.payload(),
                    action.createdAt().toString(),
                    action.source()
            ));
            redis.opsForValue().set(key, json, ttl);
        } catch (JsonProcessingException e) {
            throw new RuntimeException("Failed to serialize PendingAction", e);
        }
    }

    public Optional<PendingAction> findById(String actionId) {
        String key = KEY_PREFIX + actionId;
        String json = redis.opsForValue().get(key);
        if (json == null) return Optional.empty();
        try {
            PendingActionDto dto = objectMapper.readValue(json, PendingActionDto.class);
            PendingAction action = new PendingAction(
                    dto.actionId(),
                    WriteActionType.valueOf(dto.actionType()),
                    dto.payload(),
                    Instant.parse(dto.createdAt()),
                    dto.source()
            );
            return Optional.of(action);
        } catch (Exception e) {
            return Optional.empty();
        }
    }

    public void delete(String actionId) {
        redis.delete(KEY_PREFIX + actionId);
    }

    /**
     * List all pending actions (for HTTP UI / Streamlit). Uses KEYS — fine for dev/demo.
     */
    public List<Map<String, Object>> listPending() {
        Set<String> keys = redis.keys(KEY_PREFIX + "*");
        List<Map<String, Object>> out = new ArrayList<>();
        if (keys == null || keys.isEmpty()) {
            return out;
        }
        for (String key : keys) {
            String json = redis.opsForValue().get(key);
            if (json == null) {
                continue;
            }
            try {
                PendingActionDto dto = objectMapper.readValue(json, PendingActionDto.class);
                out.add(Map.of(
                        "actionId", dto.actionId(),
                        "actionType", dto.actionType(),
                        "payload", dto.payload() != null ? dto.payload() : Map.of(),
                        "createdAt", dto.createdAt(),
                        "source", dto.source() != null ? dto.source() : ""
                ));
            } catch (JsonProcessingException e) {
                // skip malformed
            }
        }
        return out;
    }

    private record PendingActionDto(String actionId, String actionType, Map<String, Object> payload,
                                    String createdAt, String source) {}
}
