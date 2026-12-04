package com.harness.governance;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;

/**
 * Structural parser for a skill's `governance` block.
 *
 * <p>Only structure and types are checked here; cross-field semantics live in
 * the validator. Unknown fields are rejected so typos cannot silently bypass
 * the contract.</p>
 */
public final class GovernanceParser {

    public static final List<String> CAPABILITIES =
        List.of("read", "write", "payment", "destructive");
    public static final List<String> OUTPUT_SOURCES =
        List.of("metadata", "content_json");

    private static final Set<String> ALLOWED_TOP = Set.of(
        "agent_id", "version", "approved_by", "business_intent", "owners",
        "material", "tools", "workflow", "allowed_paths", "allowed_hosts",
        "limits", "approval_required_for", "intervention"
    );
    private static final Set<String> ALLOWED_TOOL =
        Set.of("name", "capability", "idempotent", "outputs", "constraints");
    private static final Set<String> ALLOWED_OUTPUT =
        Set.of("name", "from", "path");
    private static final Set<String> ALLOWED_STEP = Set.of(
        "id", "tools", "complete", "requires", "if",
        "timeout-minutes", "continue-on-error"
    );
    private static final Set<String> ALLOWED_WORKFLOW =
        Set.of("steps", "shared_tools");
    private static final Set<String> ALLOWED_LIMITS = Set.of(
        "max_tool_calls_per_run", "max_calls_per_minute", "max_tokens_per_run",
        "approval_timeout_seconds", "signal_thresholds"
    );
    private static final Set<String> ALLOWED_OWNERS =
        Set.of("accountable", "technical");
    private static final Set<String> ALLOWED_INTERVENTION =
        Set.of("kill_switch", "fallback");

    private GovernanceParser() {
    }

    public static GovernanceBlock parse(Map<String, Object> raw) {
        return parse(raw, "governance");
    }

    public static GovernanceBlock parse(Map<String, Object> raw, String where) {
        if (raw == null) {
            throw new GovernanceError(where + " must be an object");
        }
        rejectUnknown(raw, ALLOWED_TOP, where);

        Map<String, Object> owners = asMap(
            raw.getOrDefault("owners", Map.of()), where + ".owners");
        rejectUnknown(owners, ALLOWED_OWNERS, where + ".owners");

        Object toolsRaw = require(raw, "tools", where);
        if (!(toolsRaw instanceof List<?> toolList) || toolList.isEmpty()) {
            throw new GovernanceError(where + ".tools must be a non-empty list");
        }
        List<ToolSpec> tools = new ArrayList<>();
        for (int i = 0; i < toolList.size(); i++) {
            tools.add(parseToolSpec(asMap(toolList.get(i), where + ".tools[" + i + "]"),
                where + ".tools[" + i + "]"));
        }

        Map<String, Object> intervention = asMap(
            raw.getOrDefault("intervention", Map.of()), where + ".intervention");
        rejectUnknown(intervention, ALLOWED_INTERVENTION, where + ".intervention");

        return new GovernanceBlock(
            asStr(require(raw, "agent_id", where), where + ".agent_id"),
            asStr(require(raw, "version", where), where + ".version"),
            asStr(require(raw, "approved_by", where), where + ".approved_by"),
            asStr(require(raw, "business_intent", where), where + ".business_intent"),
            asStr(require(owners, "accountable", where + ".owners"),
                where + ".owners.accountable"),
            asStr(require(owners, "technical", where + ".owners"),
                where + ".owners.technical"),
            tools,
            parseLimits(asMap(require(raw, "limits", where), where + ".limits"),
                where + ".limits"),
            asBool(raw.getOrDefault("material", false), where + ".material"),
            parseWorkflow(asMap(raw.getOrDefault("workflow", Map.of()),
                where + ".workflow"), where + ".workflow"),
            asStrList(raw.get("allowed_paths"), where + ".allowed_paths"),
            asStrList(raw.get("allowed_hosts"), where + ".allowed_hosts"),
            asStrList(raw.get("approval_required_for"),
                where + ".approval_required_for"),
            intervention.containsKey("kill_switch")
                ? asStr(intervention.get("kill_switch"), where + ".intervention.kill_switch")
                : "file",
            intervention.containsKey("fallback")
                ? asStr(intervention.get("fallback"), where + ".intervention.fallback")
                : ""
        );
    }

    private static ToolSpec parseToolSpec(Map<String, Object> raw, String where) {
        rejectUnknown(raw, ALLOWED_TOOL, where);
        String name = asStr(require(raw, "name", where), where + ".name");
        String capability = asStr(require(raw, "capability", where),
            where + ".capability");
        if (!CAPABILITIES.contains(capability)) {
            throw new GovernanceError(
                where + ".capability must be one of " + CAPABILITIES
                    + ", got " + capability);
        }
        boolean idempotent = asBool(require(raw, "idempotent", where),
            where + ".idempotent");

        Object outputsRaw = raw.getOrDefault("outputs", List.of());
        if (!(outputsRaw instanceof List<?> outputList)) {
            throw new GovernanceError(where + ".outputs must be a list");
        }
        List<ToolOutput> outputs = new ArrayList<>();
        for (int i = 0; i < outputList.size(); i++) {
            outputs.add(parseToolOutput(
                asMap(outputList.get(i), where + ".outputs[" + i + "]"),
                where + ".outputs[" + i + "]"));
        }

        Map<String, Object> constraints = asMap(
            raw.getOrDefault("constraints", Map.of()), where + ".constraints");
        return new ToolSpec(name, capability, idempotent, outputs, constraints);
    }

    private static ToolOutput parseToolOutput(Map<String, Object> raw, String where) {
        rejectUnknown(raw, ALLOWED_OUTPUT, where);
        String name = asStr(require(raw, "name", where), where + ".name");
        String source = asStr(raw.getOrDefault("from", "metadata"), where + ".from");
        if (!OUTPUT_SOURCES.contains(source)) {
            throw new GovernanceError(
                where + ".from must be one of " + OUTPUT_SOURCES + ", got " + source);
        }
        String path = asStr(raw.getOrDefault("path", ""), where + ".path");
        return new ToolOutput(name, source, path);
    }

    private static StepSpec parseStepSpec(Map<String, Object> raw, String where) {
        rejectUnknown(raw, ALLOWED_STEP, where);
        String id = asStr(require(raw, "id", where), where + ".id");
        List<String> tools = asStrList(raw.get("tools"), where + ".tools");
        if (tools.isEmpty()) {
            throw new GovernanceError(where + ".tools must bind at least one tool");
        }
        String complete = asStr(raw.getOrDefault("complete", "all"),
            where + ".complete");
        List<String> requires = asStrList(raw.get("requires"), where + ".requires");
        Object condition = raw.get("if");
        if (condition != null && !(condition instanceof String)) {
            throw new GovernanceError(where + ".if must be a string");
        }
        Integer timeout = null;
        if (raw.get("timeout-minutes") != null) {
            int value = asInt(raw.get("timeout-minutes"), where + ".timeout-minutes");
            if (value <= 0) {
                throw new GovernanceError(where + ".timeout-minutes must be positive");
            }
            timeout = value;
        }
        boolean continueOnError = asBool(
            raw.getOrDefault("continue-on-error", false),
            where + ".continue-on-error");
        return new StepSpec(id, tools, complete, requires,
            (String) condition, timeout, continueOnError);
    }

    private static WorkflowSpec parseWorkflow(Map<String, Object> raw, String where) {
        rejectUnknown(raw, ALLOWED_WORKFLOW, where);
        Object stepsRaw = raw.getOrDefault("steps", List.of());
        if (!(stepsRaw instanceof List<?> stepList)) {
            throw new GovernanceError(where + ".steps must be a list");
        }
        List<StepSpec> steps = new ArrayList<>();
        for (int i = 0; i < stepList.size(); i++) {
            steps.add(parseStepSpec(
                asMap(stepList.get(i), where + ".steps[" + i + "]"),
                where + ".steps[" + i + "]"));
        }
        List<String> shared = asStrList(raw.get("shared_tools"),
            where + ".shared_tools");
        return new WorkflowSpec(steps, shared);
    }

    private static Limits parseLimits(Map<String, Object> raw, String where) {
        rejectUnknown(raw, ALLOWED_LIMITS, where);
        Limits defaults = Limits.defaults();

        Map<String, Integer> thresholds = new LinkedHashMap<>();
        Object thresholdsRaw = raw.getOrDefault("signal_thresholds", Map.of());
        if (!(thresholdsRaw instanceof Map<?, ?> thresholdMap)) {
            throw new GovernanceError(where + ".signal_thresholds must be an object");
        }
        for (Map.Entry<?, ?> entry : thresholdMap.entrySet()) {
            Integer value = asInt(entry.getValue(),
                where + ".signal_thresholds." + entry.getKey());
            if (value < 0) {
                throw new GovernanceError(
                    where + ".signal_thresholds." + entry.getKey()
                        + " must be a non-negative integer");
            }
            thresholds.put(String.valueOf(entry.getKey()), value);
        }

        return new Limits(
            asInt(raw.getOrDefault("max_tool_calls_per_run",
                defaults.maxToolCallsPerRun()), where + ".max_tool_calls_per_run"),
            asInt(raw.getOrDefault("max_calls_per_minute",
                defaults.maxCallsPerMinute()), where + ".max_calls_per_minute"),
            asInt(raw.getOrDefault("max_tokens_per_run",
                defaults.maxTokensPerRun()), where + ".max_tokens_per_run"),
            asInt(raw.getOrDefault("approval_timeout_seconds",
                defaults.approvalTimeoutSeconds()), where + ".approval_timeout_seconds"),
            thresholds
        );
    }

    private static void rejectUnknown(Map<String, Object> data,
                                      Set<String> allowed, String where) {
        List<String> unknown = new ArrayList<>();
        for (String key : data.keySet()) {
            if (!allowed.contains(key)) {
                unknown.add(key);
            }
        }
        if (!unknown.isEmpty()) {
            throw new GovernanceError(where + " has unknown fields " + unknown
                + "; allowed " + allowed);
        }
    }

    private static Object require(Map<String, Object> data, String key, String where) {
        if (!data.containsKey(key)) {
            throw new GovernanceError(where + " is missing required field `" + key + "`");
        }
        return data.get(key);
    }

    @SuppressWarnings("unchecked")
    private static Map<String, Object> asMap(Object value, String where) {
        if (!(value instanceof Map<?, ?> map)) {
            throw new GovernanceError(where + " must be an object");
        }
        return (Map<String, Object>) map;
    }

    private static String asStr(Object value, String where) {
        if (!(value instanceof String text)) {
            throw new GovernanceError(where + " must be a string");
        }
        return text;
    }

    private static boolean asBool(Object value, String where) {
        if (!(value instanceof Boolean flag)) {
            throw new GovernanceError(where + " must be a boolean");
        }
        return flag;
    }

    private static List<String> asStrList(Object value, String where) {
        if (value == null) {
            return List.of();
        }
        if (!(value instanceof List<?> list)) {
            throw new GovernanceError(where + " must be a list of strings");
        }
        List<String> result = new ArrayList<>();
        for (Object item : list) {
            if (!(item instanceof String text)) {
                throw new GovernanceError(where + " must be a list of strings");
            }
            result.add(text);
        }
        return result;
    }

    private static int asInt(Object value, String where) {
        if (value instanceof Number number) {
            double asDouble = number.doubleValue();
            int asInt = number.intValue();
            if (asDouble != asInt) {
                throw new GovernanceError(where + " must be an integer");
            }
            return asInt;
        }
        throw new GovernanceError(where + " must be an integer");
    }
}
