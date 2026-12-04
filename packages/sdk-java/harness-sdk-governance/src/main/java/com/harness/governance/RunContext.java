package com.harness.governance;

import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

/**
 * Per-run governance state: step cursor, completion, counters.
 *
 * <p>One context per run; never shared across runs.</p>
 */
public final class RunContext {

    private final String runId;
    private final PolicySnapshot policy;
    private final List<StepSpec> steps;
    private final Set<String> sharedTools;
    private final Map<String, Set<String>> succeededTools = new LinkedHashMap<>();
    private final Map<String, Integer> toolCounts = new LinkedHashMap<>();
    private final Map<String, Integer> signals = new LinkedHashMap<>();
    private final Set<String> escalated = new LinkedHashSet<>();

    private int cursor;
    private int totalCalls;
    private int windowCalls;
    private long windowStartNanos = System.nanoTime();

    public RunContext(String runId, PolicySnapshot policy) {
        this.runId = runId;
        this.policy = policy;
        this.steps = policy.workflow().steps();
        this.sharedTools = new HashSet<>(policy.workflow().sharedTools());
        for (StepSpec step : steps) {
            succeededTools.put(step.id(), new LinkedHashSet<>());
        }
    }

    public String runId() {
        return runId;
    }

    public PolicySnapshot policy() {
        return policy;
    }

    public synchronized int cursor() {
        return cursor;
    }

    public synchronized StepSpec currentStep() {
        return cursor < steps.size() ? steps.get(cursor) : null;
    }

    public synchronized boolean isShared(String toolName) {
        return sharedTools.contains(toolName);
    }

    /** Index of the (earliest) step owning the tool, or -1. */
    public synchronized int stepIndexForTool(String toolName) {
        for (int i = 0; i < steps.size(); i++) {
            if (steps.get(i).tools().contains(toolName)) {
                return i;
            }
        }
        return -1;
    }

    /** Re-entry into a completed step is allowed only if all its tools are idempotent. */
    public synchronized boolean reentryAllowed(StepSpec step) {
        for (String toolName : step.tools()) {
            ToolSpec spec = policy.toolByName(toolName);
            if (spec == null || !spec.idempotent()) {
                return false;
            }
        }
        return true;
    }

    /**
     * Acquire one tool-call slot against the run/minute limits.
     *
     * @return false if either limit would be exceeded
     */
    public synchronized int callCount(String toolName) {
        return toolCounts.getOrDefault(toolName, 0);
    }

    public synchronized boolean acquireCall(String toolName) {
        long now = System.nanoTime();
        if (now - windowStartNanos >= 60_000_000_000L) {
            windowStartNanos = now;
            windowCalls = 0;
        }
        if (totalCalls + 1 > policy.limits().maxToolCallsPerRun()) {
            return false;
        }
        if (windowCalls + 1 > policy.limits().maxCallsPerMinute()) {
            return false;
        }
        totalCalls++;
        windowCalls++;
        toolCounts.merge(toolName, 1, Integer::sum);
        return true;
    }

    public synchronized int totalCalls() {
        return totalCalls;
    }

    public synchronized int bumpSignal(String name) {
        int count = signals.merge(name, 1, Integer::sum);
        return count;
    }

    public synchronized int signalCount(String name) {
        return signals.getOrDefault(name, 0);
    }

    public synchronized boolean signalExceeded(String name) {
        Integer threshold = policy.limits().signalThresholds().get(name);
        return threshold != null && signalCount(name) >= threshold;
    }

    public synchronized boolean markEscalated(String name) {
        return escalated.add(name);
    }

    public synchronized void recordDenial() {
        signals.merge("consecutive_denials", 1, Integer::sum);
        signals.put("consecutive_failures", 0);
    }

    public synchronized void recordAllow() {
        signals.put("consecutive_denials", 0);
    }

    public synchronized void recordFailure() {
        signals.merge("consecutive_failures", 1, Integer::sum);
        signals.put("consecutive_denials", 0);
    }

    public synchronized void recordSuccess() {
        signals.put("consecutive_failures", 0);
    }

    /** Record a successful tool call and advance the cursor over completed steps. */
    public synchronized void recordSuccess(String toolName) {
        int index = stepIndexForTool(toolName);
        if (index >= 0) {
            succeededTools.get(steps.get(index).id()).add(toolName);
        }
        while (cursor < steps.size() && isComplete(steps.get(cursor))) {
            cursor++;
        }
    }

    private boolean isComplete(StepSpec step) {
        Set<String> succeeded = succeededTools.getOrDefault(step.id(), Set.of());
        if ("any".equals(step.complete())) {
            return !succeeded.isEmpty();
        }
        if (policy.toolNames().contains(step.complete())) {
            return succeeded.contains(step.complete());
        }
        return succeeded.containsAll(step.tools());
    }
}
