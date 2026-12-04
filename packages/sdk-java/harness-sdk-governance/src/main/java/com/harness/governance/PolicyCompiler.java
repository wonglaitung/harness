package com.harness.governance;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

/**
 * Compiles one or more governance blocks into a single {@link PolicySnapshot}.
 *
 * <p>Merge rules (design §6.4.2): tool whitelist = intersection; limits = most
 * restrictive; approval list / allowed paths / hosts = union; material = OR;
 * workflows stay separate.</p>
 */
public final class PolicyCompiler {

    private PolicyCompiler() {
    }

    public static PolicySnapshot compile(List<GovernanceBlock> blocks) {
        if (blocks == null || blocks.isEmpty()) {
            throw new GovernanceError("no governance blocks to compile");
        }

        Set<String> agentIds = new LinkedHashSet<>();
        for (GovernanceBlock block : blocks) {
            agentIds.add(block.agentId());
        }
        if (agentIds.size() > 1) {
            throw new GovernanceError(
                "governance agent_id mismatch: " + agentIds
                    + "; cannot merge into one policy");
        }

        GovernanceBlock first = blocks.get(0);
        List<WorkflowSpec> workflows = new ArrayList<>();
        for (GovernanceBlock block : blocks) {
            if (!block.workflow().steps().isEmpty()) {
                workflows.add(block.workflow());
            }
        }

        return new PolicySnapshot(
            first.agentId(),
            first.version(),
            mergeTools(blocks),
            mergeLimits(blocks),
            workflows.isEmpty() ? first.workflow() : workflows.get(0),
            List.copyOf(workflows),
            blocks.stream().anyMatch(GovernanceBlock::material),
            sortedUnion(blocks, true),
            sortedUnion(blocks, false),
            sortedApprovals(blocks)
        );
    }

    private static List<ToolSpec> mergeTools(List<GovernanceBlock> blocks) {
        Set<String> common = null;
        for (GovernanceBlock block : blocks) {
            Set<String> names = block.toolNames();
            if (common == null) {
                common = new LinkedHashSet<>(names);
            } else {
                common.retainAll(names);
            }
        }

        List<ToolSpec> merged = new ArrayList<>();
        if (common == null) {
            return merged;
        }
        List<String> names = new ArrayList<>(common);
        names.sort(String::compareTo);

        for (String name : names) {
            List<ToolSpec> specs = new ArrayList<>();
            Set<String> capabilities = new LinkedHashSet<>();
            for (GovernanceBlock block : blocks) {
                ToolSpec spec = block.toolByName(name);
                if (spec != null) {
                    specs.add(spec);
                    capabilities.add(spec.capability());
                }
            }
            if (specs.isEmpty()) {
                continue;
            }
            if (capabilities.size() > 1) {
                throw new GovernanceError(
                    "tool `" + name + "` has conflicting capabilities in governance blocks: "
                        + capabilities);
            }
            ToolSpec base = specs.get(0);
            boolean idempotent = specs.stream().allMatch(ToolSpec::idempotent);
            merged.add(new ToolSpec(name, base.capability(), idempotent,
                base.outputs(), mergeConstraints(specs)));
        }
        return merged;
    }

    private static Limits mergeLimits(List<GovernanceBlock> blocks) {
        int maxToolCalls = Integer.MAX_VALUE;
        int maxCallsPerMinute = Integer.MAX_VALUE;
        int maxTokens = Integer.MAX_VALUE;
        int approvalTimeout = Integer.MAX_VALUE;
        Map<String, Integer> thresholds = new LinkedHashMap<>();

        for (GovernanceBlock block : blocks) {
            Limits limits = block.limits();
            maxToolCalls = Math.min(maxToolCalls, limits.maxToolCallsPerRun());
            maxCallsPerMinute = Math.min(maxCallsPerMinute, limits.maxCallsPerMinute());
            maxTokens = Math.min(maxTokens, limits.maxTokensPerRun());
            approvalTimeout = Math.min(approvalTimeout, limits.approvalTimeoutSeconds());
            for (Map.Entry<String, Integer> entry : limits.signalThresholds().entrySet()) {
                Integer current = thresholds.get(entry.getKey());
                thresholds.put(entry.getKey(),
                    current == null ? entry.getValue() : Math.min(current, entry.getValue()));
            }
        }
        return new Limits(maxToolCalls, maxCallsPerMinute, maxTokens,
            approvalTimeout, thresholds);
    }

    @SuppressWarnings("unchecked")
    private static Map<String, Object> mergeConstraints(List<ToolSpec> specs) {
        Map<String, Object> merged = new LinkedHashMap<>();
        List<String> required = new ArrayList<>();
        List<String> denyPaths = new ArrayList<>();
        Map<String, List<Double>> ranges = new LinkedHashMap<>();
        Map<String, List<Object>> allowedValues = new LinkedHashMap<>();

        for (ToolSpec spec : specs) {
            Map<String, Object> constraints = spec.constraints();
            if (constraints == null) {
                continue;
            }
            for (Object name : asList(constraints.get("required_fields"))) {
                if (!required.contains(String.valueOf(name))) {
                    required.add(String.valueOf(name));
                }
            }
            for (Object name : asList(constraints.get("deny_paths"))) {
                if (!denyPaths.contains(String.valueOf(name))) {
                    denyPaths.add(String.valueOf(name));
                }
            }

            Object rangesRaw = constraints.get("numeric_ranges");
            if (rangesRaw instanceof Map<?, ?> rangeMap) {
                for (Map.Entry<?, ?> entry : rangeMap.entrySet()) {
                    List<Object> bounds = asList(entry.getValue());
                    if (bounds.size() < 2) {
                        continue;
                    }
                    double low = asDouble(bounds.get(0));
                    double high = asDouble(bounds.get(1));
                    String key = String.valueOf(entry.getKey());
                    List<Double> current = ranges.get(key);
                    ranges.put(key, current == null
                        ? List.of(low, high)
                        : List.of(Math.max(current.get(0), low),
                            Math.min(current.get(1), high)));
                }
            }

            Object valuesRaw = constraints.get("allowed_values");
            if (valuesRaw instanceof Map<?, ?> valueMap) {
                for (Map.Entry<?, ?> entry : valueMap.entrySet()) {
                    String key = String.valueOf(entry.getKey());
                    List<Object> values = new ArrayList<>(asList(entry.getValue()));
                    List<Object> current = allowedValues.get(key);
                    if (current == null) {
                        allowedValues.put(key, values);
                    } else {
                        List<Object> intersection = new ArrayList<>();
                        for (Object value : current) {
                            if (values.contains(value)) {
                                intersection.add(value);
                            }
                        }
                        allowedValues.put(key, intersection);
                    }
                }
            }
        }

        if (!required.isEmpty()) {
            merged.put("required_fields", required);
        }
        if (!denyPaths.isEmpty()) {
            merged.put("deny_paths", denyPaths);
        }
        if (!ranges.isEmpty()) {
            merged.put("numeric_ranges", new LinkedHashMap<>(ranges));
        }
        if (!allowedValues.isEmpty()) {
            merged.put("allowed_values", new LinkedHashMap<>(allowedValues));
        }

        for (String key : List.of("max_amount", "min_amount", "max_calls_per_run")) {
            boolean isMax = key.endsWith("max_amount") || key.equals("max_calls_per_run");
            Object current = null;
            for (ToolSpec spec : specs) {
                Map<String, Object> constraints = spec.constraints();
                if (constraints == null || constraints.get(key) == null) {
                    continue;
                }
                Object value = constraints.get(key);
                if (current == null) {
                    current = value;
                } else {
                    double a = asDouble(current);
                    double b = asDouble(value);
                    current = (isMax ? a <= b : a >= b) ? current : value;
                }
            }
            if (current != null) {
                merged.put(key, current);
            }
        }

        for (ToolSpec spec : specs) {
            Map<String, Object> constraints = spec.constraints();
            if (constraints != null && constraints.get("amount_field") != null) {
                merged.put("amount_field", constraints.get("amount_field"));
                break;
            }
        }
        return merged;
    }

    private static List<Object> asList(Object value) {
        if (value instanceof List<?> list) {
            return new ArrayList<>((List<Object>) list);
        }
        return List.of();
    }

    private static double asDouble(Object value) {
        if (value instanceof Number number) {
            return number.doubleValue();
        }
        throw new GovernanceError("constraint value must be numeric: " + value);
    }

    private static List<String> sortedUnion(List<GovernanceBlock> blocks, boolean paths) {
        Set<String> values = new LinkedHashSet<>();
        for (GovernanceBlock block : blocks) {
            values.addAll(paths ? block.allowedPaths() : block.allowedHosts());
        }
        List<String> sorted = new ArrayList<>(values);
        sorted.sort(String::compareTo);
        return sorted;
    }

    private static List<String> sortedApprovals(List<GovernanceBlock> blocks) {
        Set<String> values = new LinkedHashSet<>();
        for (GovernanceBlock block : blocks) {
            values.addAll(block.approvalRequiredFor());
        }
        List<String> sorted = new ArrayList<>(values);
        sorted.sort(String::compareTo);
        return sorted;
    }
}
