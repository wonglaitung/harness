package com.harness.governance;

import java.util.Map;

/**
 * Optional review-queue sink. Governance signals that require human review are
 * forwarded here; when absent, an event is recorded instead of silently
 * dropping the signal.
 */
public interface ReviewSink {

    /**
     * Enqueue a review item.
     *
     * @param source  origin (e.g. {@code governance:step_violations})
     * @param message human-readable reason
     * @param metadata optional context (run_id, agent_id, signal)
     */
    void enqueue(String source, String message, Map<String, Object> metadata);
}
