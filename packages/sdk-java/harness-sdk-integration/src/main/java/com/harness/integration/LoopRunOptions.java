package com.harness.integration;

import java.util.function.Predicate;

import com.harness.governance.GovernanceGateway;
import com.harness.governance.RunContext;

/**
 * Per-run loop overrides.
 *
 * <p>Keeps skill filter, injected system prompt and governance context local to
 * one run instead of mutating shared loop fields.</p>
 */
public record LoopRunOptions(
    Predicate<String> toolFilter,
    String systemPrompt,
    GovernanceGateway governanceGateway,
    RunContext governanceContext
) {

    public static LoopRunOptions defaults() {
        return new LoopRunOptions(null, null, null, null);
    }
}
