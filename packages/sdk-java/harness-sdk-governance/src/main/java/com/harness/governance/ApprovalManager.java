package com.harness.governance;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.Instant;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.UUID;
import java.util.stream.Stream;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;

/**
 * File-based approval queue. Requests are bound to agent + tool + args hash.
 */
public final class ApprovalManager {

    private final Path directory;
    private final ObjectMapper mapper = new ObjectMapper();

    public ApprovalManager(Path directory) {
        this.directory = directory;
    }

    /** Create (or reuse a pending) request; returns its id. */
    public synchronized String request(String agentId, String toolName, String argsHash) {
        try {
            Files.createDirectories(directory);
            String existing = findRequest(agentId, toolName, argsHash, "pending");
            if (existing != null) {
                return existing;
            }
            String id = UUID.randomUUID().toString();
            Map<String, Object> data = new LinkedHashMap<>();
            data.put("id", id);
            data.put("agent_id", agentId);
            data.put("tool", toolName);
            data.put("args_hash", argsHash);
            data.put("status", "pending");
            data.put("actor", "");
            data.put("reason", "");
            data.put("created_at", Instant.now().toString());
            write(id, data);
            return id;
        } catch (IOException e) {
            throw new GovernanceError("failed to create approval request: " + e.getMessage());
        }
    }

    public synchronized boolean isApproved(String agentId, String toolName, String argsHash) {
        return findRequest(agentId, toolName, argsHash, "approved") != null;
    }

    public synchronized boolean decide(String requestId, boolean approved,
                                       String actor, String reason) {
        try {
            Path file = fileFor(requestId);
            if (!Files.exists(file)) {
                return false;
            }
            JsonNode node = mapper.readTree(file.toFile());
            Map<String, Object> data = mapper.convertValue(node, Map.class);
            data.put("status", approved ? "approved" : "rejected");
            data.put("actor", actor == null ? "" : actor);
            data.put("reason", reason == null ? "" : reason);
            data.put("decided_at", Instant.now().toString());
            write(requestId, data);
            return true;
        } catch (IOException e) {
            throw new GovernanceError("failed to update approval: " + e.getMessage());
        }
    }

    private String findRequest(String agentId, String toolName, String argsHash,
                               String status) {
        if (!Files.exists(directory)) {
            return null;
        }
        try (Stream<Path> files = Files.list(directory)) {
            for (Path file : files.filter(p -> p.toString().endsWith(".json")).toList()) {
                JsonNode node = mapper.readTree(file.toFile());
                if (status.equals(node.path("status").asText())
                        && agentId.equals(node.path("agent_id").asText())
                        && toolName.equals(node.path("tool").asText())
                        && argsHash.equals(node.path("args_hash").asText())) {
                    return node.path("id").asText();
                }
            }
        } catch (IOException e) {
            return null;
        }
        return null;
    }

    private void write(String id, Map<String, Object> data) throws IOException {
        Files.createDirectories(directory);
        mapper.writeValue(fileFor(id).toFile(), data);
    }

    private Path fileFor(String requestId) {
        String safe = requestId.replaceAll("[^A-Za-z0-9_.-]", "_");
        return directory.resolve(safe + ".json");
    }
}
