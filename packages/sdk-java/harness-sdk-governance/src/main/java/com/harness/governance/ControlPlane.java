package com.harness.governance;

import java.io.IOException;
import java.nio.file.AtomicMoveNotSupportedException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.time.Instant;
import java.util.LinkedHashMap;
import java.util.Map;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;

/**
 * File-based kill switch: {@code <dir>/<agent_id>.json}.
 *
 * <p>Missing file = ACTIVE; unreadable/corrupt file = SUSPENDED.</p>
 */
public final class ControlPlane {

    private final Path directory;
    private final ObjectMapper mapper = new ObjectMapper();

    public ControlPlane(Path directory) {
        this.directory = directory;
    }

    public ControlState read(String agentId) {
        Path file = fileFor(agentId);
        if (!Files.exists(file)) {
            return ControlState.ACTIVE;
        }
        try {
            JsonNode node = mapper.readTree(file.toFile());
            String state = node.path("state").asText("");
            return ControlState.valueOf(state.trim().toUpperCase());
        } catch (IOException | IllegalArgumentException e) {
            return ControlState.SUSPENDED;
        }
    }

    public String readReason(String agentId) {
        Path file = fileFor(agentId);
        if (!Files.exists(file)) {
            return "";
        }
        try {
            return mapper.readTree(file.toFile()).path("reason").asText("");
        } catch (IOException e) {
            return "unreadable control file";
        }
    }

    public void write(String agentId, ControlState state, String reason) {
        try {
            Files.createDirectories(directory);
            Map<String, Object> data = new LinkedHashMap<>();
            data.put("agent_id", agentId);
            data.put("state", state.name().toLowerCase());
            data.put("reason", reason == null ? "" : reason);
            data.put("updated_at", Instant.now().toString());

            Path target = fileFor(agentId);
            Path temp = Files.createTempFile(directory, "control-", ".tmp");
            mapper.writeValue(temp.toFile(), data);
            try {
                Files.move(temp, target, StandardCopyOption.REPLACE_EXISTING,
                    StandardCopyOption.ATOMIC_MOVE);
            } catch (AtomicMoveNotSupportedException e) {
                Files.move(temp, target, StandardCopyOption.REPLACE_EXISTING);
            }
        } catch (IOException e) {
            throw new GovernanceError("failed to write control state: " + e.getMessage());
        }
    }

    private Path fileFor(String agentId) {
        String safe = agentId.replaceAll("[^A-Za-z0-9_.-]", "_");
        return directory.resolve(safe + ".json");
    }
}
