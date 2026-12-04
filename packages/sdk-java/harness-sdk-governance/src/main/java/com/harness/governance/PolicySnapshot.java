package com.harness.governance;

import java.util.LinkedHashSet;
import java.util.List;
import java.util.Set;

/**
 * Compiled runtime policy for one governed run.
 */
public record PolicySnapshot(
    String agentId,
    String version,
    List<ToolSpec> tools,
    Limits limits,
    WorkflowSpec workflow,
    List<WorkflowSpec> workflows,
    boolean material,
    List<String> allowedPaths,
    List<String> allowedHosts,
    List<String> approvalRequiredFor
) {

    public List<WorkflowSpec> allWorkflows() {
        return workflows.isEmpty() ? List.of(workflow) : workflows;
    }

    public Set<String> toolNames() {
        Set<String> names = new LinkedHashSet<>();
        for (ToolSpec tool : tools) {
            names.add(tool.name());
        }
        return names;
    }

    public ToolSpec toolByName(String name) {
        for (ToolSpec tool : tools) {
            if (tool.name().equals(name)) {
                return tool;
            }
        }
        return null;
    }

    /**
     * Whether the tool requires human approval.
     *
     * <p>payment/destructive always require approval; write only when declared;
     * read never.</p>
     */
    public boolean requiresApproval(String toolName) {
        ToolSpec spec = toolByName(toolName);
        if (spec == null) {
            return false;
        }
        if ("payment".equals(spec.capability()) || "destructive".equals(spec.capability())) {
            return true;
        }
        if ("write".equals(spec.capability())) {
            if (approvalRequiredFor.contains(toolName)) {
                return true;
            }
            for (StepSpec step : workflow.steps()) {
                if (step.tools().contains(toolName)
                        && approvalRequiredFor.contains(step.id())) {
                    return true;
                }
            }
        }
        return false;
    }
}
