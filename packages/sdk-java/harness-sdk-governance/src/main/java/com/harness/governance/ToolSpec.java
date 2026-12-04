package com.harness.governance;

import java.util.List;
import java.util.Map;

/**
 * Tool contract declared in a governance block.
 */
public record ToolSpec(
    String name,
    String capability,
    boolean idempotent,
    List<ToolOutput> outputs,
    Map<String, Object> constraints
) {
}
