package com.harness.governance;

import java.util.LinkedHashMap;
import java.util.Map;

/**
 * Deterministic runtime gate for governed tool calls.
 *
 * <p>Scope: kill switch, whitelist, approval binding, limits, step cursor,
 * shared tools and re-entry. Constraint/path/host evaluation follows later.</p>
 */
public final class GovernanceGateway {

    private final PolicySnapshot policy;
    private final String agentId;
    private final ControlPlane control;
    private final ApprovalManager approvals;
    private final GovernanceEventLog events;

    public GovernanceGateway(PolicySnapshot policy) {
        this(policy, policy.agentId(), null, null, null);
    }

    public GovernanceGateway(PolicySnapshot policy, String agentId,
                             ControlPlane control, ApprovalManager approvals,
                             GovernanceEventLog events) {
        this.policy = policy;
        this.agentId = agentId;
        this.control = control;
        this.approvals = approvals;
        this.events = events;
    }

    public PolicySnapshot policy() {
        return policy;
    }

    public Decision check(RunContext context, String toolName,
                          Map<String, Object> arguments) {
        Decision decision = evaluate(context, toolName, arguments);
        logDecision(context, toolName, arguments, decision);
        return decision;
    }

    private Decision evaluate(RunContext context, String toolName,
                              Map<String, Object> arguments) {
        if (context == null) {
            return Decision.deny("context", "missing governance context");
        }

        if (control != null) {
            ControlState state = control.read(agentId);
            if (state != ControlState.ACTIVE) {
                String reason = control.readReason(agentId);
                return Decision.deny("control",
                    "agent is " + state.name().toLowerCase()
                        + (reason.isEmpty() ? "" : ": " + reason));
            }
        }

        ToolSpec spec = policy.toolByName(toolName);
        if (spec == null) {
            return Decision.deny("whitelist",
                "tool `" + toolName + "` is not in the governance whitelist");
        }

        if (policy.requiresApproval(toolName)) {
            String argsHash = ArgsHash.of(arguments);
            if (approvals == null || !approvals.isApproved(agentId, toolName, argsHash)) {
                if (approvals != null) {
                    approvals.request(agentId, toolName, argsHash);
                }
                return Decision.deny("approval",
                    "tool `" + toolName + "` requires approval");
            }
        }

        if (!context.acquireCall()) {
            return Decision.deny("limit",
                "tool call limit exceeded for this run/minute");
        }

        if (context.isShared(toolName)) {
            return Decision.allow("shared tool");
        }

        int index = context.stepIndexForTool(toolName);
        if (index < 0) {
            return Decision.deny("step",
                "tool `" + toolName + "` is not attributed to any step");
        }

        int cursor = context.cursor();
        if (index > cursor) {
            StepSpec current = context.currentStep();
            return Decision.deny("step",
                "step violation: current step is `"
                    + (current == null ? "none" : current.id())
                    + "`, but `" + toolName + "` belongs to a later step");
        }
        if (index < cursor) {
            StepSpec step = policy.workflow().steps().get(index);
            if (context.reentryAllowed(step)) {
                return Decision.allow("step reentry");
            }
            return Decision.deny("reentry",
                "step `" + step.id() + "` already completed and contains "
                    + "non-idempotent tools; reentry denied");
        }
        return Decision.allow("current step `" + stepsId(context) + "`");
    }

    /** Record the execution result so step completion/cursor can advance. */
    public void recordResult(RunContext context, String toolName, boolean success) {
        if (context != null && success) {
            context.recordSuccess(toolName);
        }
        if (events != null && context != null) {
            Map<String, Object> fields = new LinkedHashMap<>();
            fields.put("run_id", context.runId());
            fields.put("agent_id", agentId);
            fields.put("tool", toolName);
            fields.put("success", success);
            events.log("tool_call_result", fields);
        }
    }

    private void logDecision(RunContext context, String toolName,
                             Map<String, Object> arguments, Decision decision) {
        if (events == null || context == null) {
            return;
        }
        Map<String, Object> fields = new LinkedHashMap<>();
        fields.put("run_id", context.runId());
        fields.put("agent_id", agentId);
        fields.put("tool", toolName);
        fields.put("allowed", decision.allowed());
        fields.put("rule", decision.rule());
        fields.put("args_hash", ArgsHash.of(arguments));
        events.log("tool_call_decision", fields);
    }

    private String stepsId(RunContext context) {
        StepSpec current = context.currentStep();
        return current == null ? "none" : current.id();
    }
}
