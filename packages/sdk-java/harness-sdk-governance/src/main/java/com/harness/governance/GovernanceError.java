package com.harness.governance;

/**
 * Governance block parse or validation failure.
 *
 * <p>Under strict mode any GovernanceError means the block is not usable
 * (fail-closed).</p>
 */
public class GovernanceError extends RuntimeException {

    public GovernanceError(String message) {
        super(message);
    }
}
