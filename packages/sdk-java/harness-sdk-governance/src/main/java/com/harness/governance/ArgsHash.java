package com.harness.governance;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.Map;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.SerializationFeature;

/**
 * Stable SHA-256 hash of tool arguments (no raw values in logs/approvals).
 */
public final class ArgsHash {

    private static final ObjectMapper MAPPER = new ObjectMapper()
        .configure(SerializationFeature.ORDER_MAP_ENTRIES_BY_KEYS, true);

    private ArgsHash() {
    }

    public static String of(Map<String, Object> arguments) {
        try {
            byte[] json = MAPPER.writeValueAsBytes(
                arguments == null ? Map.of() : arguments);
            MessageDigest digest = MessageDigest.getInstance("SHA-256");
            byte[] hash = digest.digest(json);
            StringBuilder hex = new StringBuilder(hash.length * 2);
            for (byte value : hash) {
                hex.append(String.format("%02x", value));
            }
            return hex.toString();
        } catch (JsonProcessingException | NoSuchAlgorithmException e) {
            throw new GovernanceError("failed to hash tool arguments: " + e.getMessage());
        }
    }
}
