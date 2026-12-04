package com.harness.governance;

import java.util.Map;

/**
 * Runtime limits for one governed run.
 */
public record Limits(
    int maxToolCallsPerRun,
    int maxCallsPerMinute,
    int maxTokensPerRun,
    int approvalTimeoutSeconds,
    Map<String, Integer> signalThresholds
) {

    public static Limits defaults() {
        return new Limits(50, 20, 200_000, 300, Map.of());
    }
}
