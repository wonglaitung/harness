package com.harness.governance;

import java.nio.file.Path;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;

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
    private final ObjectMapper mapper = new ObjectMapper();
    private final ReviewSink reviewSink;

    public GovernanceGateway(PolicySnapshot policy) {
        this(policy, policy.agentId(), null, null, null, null);
    }

    public GovernanceGateway(PolicySnapshot policy, String agentId,
                             ControlPlane control, ApprovalManager approvals,
                             GovernanceEventLog events) {
        this(policy, agentId, control, approvals, events, null);
    }

    public GovernanceGateway(PolicySnapshot policy, String agentId,
                             ControlPlane control, ApprovalManager approvals,
                             GovernanceEventLog events, ReviewSink reviewSink) {
        this.policy = policy;
        this.agentId = agentId;
        this.control = control;
        this.approvals = approvals;
        this.events = events;
        this.reviewSink = reviewSink;
    }

    public PolicySnapshot policy() {
        return policy;
    }

    public Decision check(RunContext context, String toolName,
                          Map<String, Object> arguments) {
        Decision decision = evaluate(context, toolName, arguments);
        if (decision.allowed()) {
            context.recordAllow();
        } else {
            onDeny(context, toolName, decision);
        }
        logDecision(context, toolName, arguments, decision);
        return decision;
    }

    private void onDeny(RunContext context, String toolName, Decision decision) {
        context.recordDenial();
        escalate(context, "consecutive_denials");
        String signal = switch (decision.rule()) {
            case "whitelist", "permission" -> "out_of_scope_attempts";
            case "step" -> "step_violations";
            case "reentry" -> "step_reentry";
            case "guard" -> "guard_unresolved";
            default -> null;
        };
        if (signal != null) {
            int count = context.bumpSignal(signal);
            logSignal(context, signal, count);
            escalate(context, signal);
        }
    }

    private void escalate(RunContext context, String signal) {
        if (!context.signalExceeded(signal) || !context.markEscalated(signal)) {
            return;
        }
        boolean suspend = "step_violations".equals(signal)
            || "out_of_scope_attempts".equals(signal);
        boolean review = Set.of("consecutive_denials", "guard_unresolved",
            "approval_timeout", "branch_overlap", "out_of_scope_attempts")
            .contains(signal);
        if (suspend && control != null) {
            try {
                control.write(agentId, ControlState.SUSPENDED,
                    "governance signal threshold: " + signal);
                logControl(context, "suspend", signal);
            } catch (RuntimeException e) {
                logControl(context, "suspend_failed", e.getMessage());
            }
        }
        if (review) {
            enqueueReview(context, signal);
        }
    }

    private void enqueueReview(RunContext context, String signal) {
        Map<String, Object> metadata = new LinkedHashMap<>();
        metadata.put("run_id", context.runId());
        metadata.put("agent_id", agentId);
        metadata.put("signal", signal);
        if (reviewSink == null) {
            logControl(context, "review_unavailable", signal);
            return;
        }
        try {
            reviewSink.enqueue("governance:" + signal,
                "governance signal threshold: " + signal, metadata);
            logControl(context, "review_enqueued", signal);
        } catch (RuntimeException e) {
            logControl(context, "review_failed", signal + ": " + e.getMessage());
        }
    }

    private void logControl(RunContext context, String action, String detail) {
        if (events == null) {
            return;
        }
        Map<String, Object> fields = new LinkedHashMap<>();
        fields.put("run_id", context.runId());
        fields.put("agent_id", agentId);
        fields.put("action", action);
        fields.put("detail", detail);
        events.log("control_plane", fields);
    }

    private void logSignal(RunContext context, String signal, int count) {
        if (events == null) {
            return;
        }
        Map<String, Object> fields = new LinkedHashMap<>();
        fields.put("run_id", context.runId());
        fields.put("agent_id", agentId);
        fields.put("signal", signal);
        fields.put("count", count);
        events.log("signal", fields);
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

        skipFalseConditionSteps(context);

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

        Decision constraintDenied = checkConstraints(context, toolName, spec, arguments);
        if (constraintDenied != null) {
            return constraintDenied;
        }

        Decision permissionDenied = checkPermissions(toolName, spec, arguments);
        if (permissionDenied != null) {
            return permissionDenied;
        }

        if (!context.acquireCall(toolName)) {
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
            if ("skipped".equals(context.outcome(step.id()))) {
                return Decision.deny("step",
                    "step `" + step.id() + "` was skipped by its condition");
            }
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
        recordResult(context, toolName, success, null, null);
    }

    public void recordResult(RunContext context, String toolName, boolean success,
                             Map<String, Object> metadata, String content) {
        if (context != null) {
            if (success) {
                recordOutputs(context, toolName, metadata, content);
                context.recordSuccess(toolName);
                context.recordSuccess();
            } else {
                context.recordFailure();
            }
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

    private void skipFalseConditionSteps(RunContext context) {
        while (true) {
            StepSpec step = context.currentStep();
            if (step == null || step.condition() == null || step.condition().isBlank()) {
                return;
            }
            boolean condition;
            try {
                condition = ExpressionEvaluator.evaluateBoolean(
                    step.condition(), context.evalContext());
            } catch (ExpressionEvaluator.ExpressionError e) {
                int count = context.bumpSignal("guard_unresolved");
                logSignal(context, "guard_unresolved", count);
                escalate(context, "guard_unresolved");
                condition = false; // fail-closed: treat unresolved as false
            }
            if (condition) {
                return;
            }
            context.markSkipped(step);
            if (events != null) {
                Map<String, Object> fields = new LinkedHashMap<>();
                fields.put("run_id", context.runId());
                fields.put("agent_id", agentId);
                fields.put("step", step.id());
                events.log("step_skipped", fields);
            }
        }
    }

    private void recordOutputs(RunContext context, String toolName,
                               Map<String, Object> metadata, String content) {
        ToolSpec spec = policy.toolByName(toolName);
        if (spec == null || spec.outputs().isEmpty()) {
            return;
        }
        int index = context.stepIndexForTool(toolName);
        if (index < 0) {
            return;
        }
        String stepId = policy.workflow().steps().get(index).id();
        Map<String, String> outputs = new LinkedHashMap<>();
        for (ToolOutput output : spec.outputs()) {
            Object value = outputValue(output, metadata, content);
            if (value != null) {
                outputs.put(output.name(), String.valueOf(value));
            }
        }
        context.recordOutputs(stepId, outputs);
    }

    private Object outputValue(ToolOutput output, Map<String, Object> metadata,
                               String content) {
        if ("metadata".equals(output.source())) {
            return navigate(metadata, output.path());
        }
        if ("content_json".equals(output.source())) {
            if (content == null || content.isBlank()) {
                return null;
            }
            try {
                JsonNode node = mapper.readTree(content);
                for (String part : output.path().split("\\.")) {
                    if (node == null || !node.has(part)) {
                        return null;
                    }
                    node = node.get(part);
                }
                return node == null ? null : node.asText();
            } catch (Exception e) {
                return null;
            }
        }
        return null;
    }

    @SuppressWarnings("unchecked")
    private Object navigate(Map<String, Object> data, String path) {
        if (data == null || path == null || path.isBlank()) {
            return null;
        }
        Object current = data;
        for (String part : path.split("\\.")) {
            if (!(current instanceof Map<?, ?> map)) {
                return null;
            }
            current = map.get(part);
        }
        return current;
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

    private Decision checkConstraints(RunContext context, String toolName,
                                      ToolSpec spec, Map<String, Object> arguments) {
        Map<String, Object> constraints = spec.constraints();
        ConstraintResult result = ConstraintEvaluator.evaluate(arguments, constraints);
        if (!result.ok()) {
            return Decision.deny("constraint", String.join("; ", result.messages()));
        }
        Object maxCalls = constraints.get("max_calls_per_run");
        if (maxCalls instanceof Integer limit && context.callCount(toolName) >= limit) {
            return Decision.deny("constraint",
                "tool `" + toolName + "` reached max_calls_per_run (" + limit + ")");
        }
        return null;
    }

    private Decision checkPermissions(String toolName, ToolSpec spec,
                                      Map<String, Object> arguments) {
        Object target = arguments.get("path");
        if (target == null) {
            target = arguments.get("file_path");
        }
        if (target != null && !policy.allowedPaths().isEmpty()
                && !withinAny(String.valueOf(target), policy.allowedPaths())) {
            return Decision.deny("permission",
                "path is outside governance allowed_paths");
        }

        Object host = arguments.get("host");
        if (host == null) {
            host = arguments.get("url");
        }
        if (host != null && !policy.allowedHosts().isEmpty()) {
            String hostname = hostname(String.valueOf(host));
            if (!hostAllowed(hostname, policy.allowedHosts())) {
                return Decision.deny("permission",
                    "host is outside governance allowed_hosts");
            }
        }
        return null;
    }

    private boolean withinAny(String target, List<String> prefixes) {
        Path path = resolve(target);
        for (String prefix : prefixes) {
            Path root = resolve(prefix);
            if (path.equals(root) || path.startsWith(root)) {
                return true;
            }
        }
        return false;
    }

    private Path resolve(String value) {
        String expanded = value;
        if (expanded.startsWith("~")) {
            expanded = System.getProperty("user.home") + expanded.substring(1);
        }
        return Path.of(expanded).toAbsolutePath().normalize();
    }

    private String hostname(String target) {
        String host = target;
        if (host.contains("://")) {
            host = host.substring(host.indexOf("://") + 3);
        }
        host = host.split("/", 2)[0];
        if (host.contains("@")) {
            host = host.substring(host.lastIndexOf('@') + 1);
        }
        if (host.contains(":")) {
            host = host.substring(0, host.indexOf(':'));
        }
        return host.trim().toLowerCase();
    }

    private boolean hostAllowed(String hostname, List<String> allowed) {
        for (String entry : allowed) {
            String candidate = entry.trim().toLowerCase();
            if (candidate.startsWith("*.")) {
                if (hostname.endsWith(candidate.substring(1))) {
                    return true;
                }
            } else if (hostname.equals(candidate)) {
                return true;
            }
        }
        return false;
    }

    private String stepsId(RunContext context) {
        StepSpec current = context.currentStep();
        return current == null ? "none" : current.id();
    }
}
