package com.harness.governance;

import java.util.List;
import java.util.Map;

/**
 * Governance assembly result. {@code policy == null} means fail-closed.
 */
public record GovernanceSetup(
    PolicySnapshot policy,
    List<String> errors,
    List<GovernanceBlock> blocks,
    Map<String, String> skillAgents
) {
}
