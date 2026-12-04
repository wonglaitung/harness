package com.harness.governance;

import java.util.LinkedHashSet;
import java.util.List;
import java.util.Set;

/**
 * A skill's governance block (authorization declaration).
 */
public record GovernanceBlock(
    String agentId,
    String version,
    String approvedBy,
    String businessIntent,
    String ownersAccountable,
    String ownersTechnical,
    List<ToolSpec> tools,
    Limits limits,
    boolean material,
    WorkflowSpec workflow,
    List<String> allowedPaths,
    List<String> allowedHosts,
    List<String> approvalRequiredFor,
    String interventionKillSwitch,
    String interventionFallback
) {

    public ToolSpec toolByName(String name) {
        for (ToolSpec tool : tools) {
            if (tool.name().equals(name)) {
                return tool;
            }
        }
        return null;
    }

    public Set<String> toolNames() {
        Set<String> names = new LinkedHashSet<>();
        for (ToolSpec tool : tools) {
            names.add(tool.name());
        }
        return names;
    }
}
