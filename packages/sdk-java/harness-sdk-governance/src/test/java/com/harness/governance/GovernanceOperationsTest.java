package com.harness.governance;

import static org.junit.jupiter.api.Assertions.*;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.Map;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import org.yaml.snakeyaml.Yaml;

class GovernanceOperationsTest {

    @TempDir
    Path dir;

    @SuppressWarnings("unchecked")
    private PolicySnapshot policy(String yaml) {
        GovernanceBlock block = GovernanceParser.parse(
            (Map<String, Object>) new Yaml().load(yaml));
        return PolicyCompiler.compile(List.of(block));
    }

    private String base(String tool, String capability) {
        return """
            agent_id: a
            version: 1.0.0
            approved_by: owner
            business_intent: intent
            owners:
              accountable: a
              technical: b
            tools:
              - name: %s
                capability: %s
                idempotent: true
            workflow:
              steps:
                - id: act
                  tools: [%s]
            limits: {}
            """.formatted(tool, capability, tool);
    }

    @Test
    void testControlPlaneMissingIsActiveAndCorruptIsSuspended() throws Exception {
        ControlPlane control = new ControlPlane(dir.resolve("control"));

        assertEquals(ControlState.ACTIVE, control.read("a"));

        control.write("a", ControlState.SUSPENDED, "maintenance");
        assertEquals(ControlState.SUSPENDED, control.read("a"));

        Files.writeString(dir.resolve("control").resolve("broken.json"), "not json");
        assertEquals(ControlState.SUSPENDED, control.read("broken"));
    }

    @Test
    void testApprovalBoundToArgsHash() {
        ApprovalManager approvals = new ApprovalManager(dir.resolve("approvals"));
        String hash = ArgsHash.of(Map.of("amount", 100));

        String id = approvals.request("a", "pay", hash);
        assertFalse(approvals.isApproved("a", "pay", hash));
        assertFalse(approvals.isApproved("a", "pay", ArgsHash.of(Map.of("amount", 999))));

        assertTrue(approvals.decide(id, true, "ops", "ok"));
        assertTrue(approvals.isApproved("a", "pay", hash));
    }

    @Test
    void testSuspendedAgentDeniedAndEventLogged() throws Exception {
        PolicySnapshot policy = policy(base("read_api", "read"));
        ControlPlane control = new ControlPlane(dir.resolve("control"));
        ApprovalManager approvals = new ApprovalManager(dir.resolve("approvals"));
        GovernanceEventLog events = new GovernanceEventLog(dir.resolve("audit"));
        control.write("a", ControlState.SUSPENDED, "maintenance");

        GovernanceGateway gateway = new GovernanceGateway(
            policy, "a", control, approvals, events);
        Decision decision = gateway.check(
            new RunContext("run-1", policy), "read_api", Map.of());

        assertFalse(decision.allowed());
        assertEquals("control", decision.rule());

        Path log = Files.walk(dir.resolve("audit"))
            .filter(p -> p.toString().endsWith(".jsonl"))
            .findFirst().orElseThrow();
        assertTrue(Files.readString(log).contains("tool_call_decision"));
    }

    @Test
    void testApprovalUnlocksTool() {
        PolicySnapshot policy = policy(base("pay", "payment"));
        ApprovalManager approvals = new ApprovalManager(dir.resolve("approvals"));
        GovernanceGateway gateway = new GovernanceGateway(
            policy, "a", null, approvals, null);
        RunContext context = new RunContext("run-1", policy);
        String hash = ArgsHash.of(Map.of("amount", 100));

        Decision first = gateway.check(context, "pay", Map.of("amount", 100));
        assertFalse(first.allowed());
        assertEquals("approval", first.rule());

        String id = approvals.request("a", "pay", hash);
        assertTrue(approvals.decide(id, true, "ops", "ok"));

        Decision second = gateway.check(context, "pay", Map.of("amount", 100));
        assertTrue(second.allowed(), second.reason());
    }

    @Test
    void testAllowedPathsEnforced() {
        String yaml = """
            agent_id: a
            version: 1.0.0
            approved_by: owner
            business_intent: intent
            owners:
              accountable: a
              technical: b
            tools:
              - name: read_file
                capability: read
                idempotent: true
            workflow:
              steps:
                - id: read
                  tools: [read_file]
            allowed_paths: ["%s"]
            limits: {}
            """.formatted(dir.resolve("safe").toString());
        PolicySnapshot policy = policy(yaml);
        GovernanceGateway gateway = new GovernanceGateway(policy);
        RunContext context = new RunContext("run-1", policy);

        assertTrue(gateway.check(context, "read_file",
            Map.of("path", dir.resolve("safe").resolve("a.txt").toString())).allowed());
        Decision outside = gateway.check(context, "read_file",
            Map.of("path", dir.resolve("other").resolve("a.txt").toString()));
        assertFalse(outside.allowed());
        assertEquals("permission", outside.rule());
    }

    @Test
    void testAllowedHostsEnforced() {
        String yaml = """
            agent_id: a
            version: 1.0.0
            approved_by: owner
            business_intent: intent
            owners:
              accountable: a
              technical: b
            tools:
              - name: fetch_url
                capability: read
                idempotent: true
            workflow:
              steps:
                - id: fetch
                  tools: [fetch_url]
            allowed_hosts: ["*.example.com"]
            limits: {}
            """;
        PolicySnapshot policy = policy(yaml);
        GovernanceGateway gateway = new GovernanceGateway(policy);
        RunContext context = new RunContext("run-1", policy);

        assertTrue(gateway.check(context, "fetch_url",
            Map.of("url", "https://api.example.com/x")).allowed());
        Decision outside = gateway.check(context, "fetch_url",
            Map.of("url", "https://evil.com/x"));
        assertFalse(outside.allowed());
        assertEquals("permission", outside.rule());
    }

    @Test
    void testConstraintAndPerToolCallLimit() {
        String yaml = """
            agent_id: a
            version: 1.0.0
            approved_by: owner
            business_intent: intent
            owners:
              accountable: a
              technical: b
            tools:
              - name: pay
                capability: write
                idempotent: true
                constraints:
                  numeric_ranges:
                    amount: [10, 100]
                  max_calls_per_run: 1
            workflow:
              steps:
                - id: act
                  tools: [pay]
            limits: {}
            """;
        PolicySnapshot policy = policy(yaml);
        GovernanceGateway gateway = new GovernanceGateway(policy);
        RunContext context = new RunContext("run-1", policy);

        Decision violation = gateway.check(context, "pay", Map.of("amount", 500));
        assertFalse(violation.allowed());
        assertEquals("constraint", violation.rule());

        assertTrue(gateway.check(context, "pay", Map.of("amount", 50)).allowed());
        Decision exceeded = gateway.check(context, "pay", Map.of("amount", 50));
        assertFalse(exceeded.allowed());
        assertEquals("constraint", exceeded.rule());
    }

    @Test
    void testStepViolationThresholdSuspends() {
        String yaml = """
            agent_id: a
            version: 1.0.0
            approved_by: owner
            business_intent: intent
            owners:
              accountable: a
              technical: b
            tools:
              - name: read_api
                capability: read
                idempotent: true
              - name: aml
                capability: write
                idempotent: true
            workflow:
              steps:
                - id: collect
                  tools: [read_api]
                - id: check
                  tools: [aml]
            limits:
              signal_thresholds:
                step_violations: 1
            """;
        PolicySnapshot policy = policy(yaml);
        ControlPlane control = new ControlPlane(dir.resolve("control"));
        GovernanceGateway gateway = new GovernanceGateway(
            policy, "a", control, null, null);
        RunContext context = new RunContext("run-1", policy);

        Decision decision = gateway.check(context, "aml", Map.of());

        assertFalse(decision.allowed());
        assertEquals("step", decision.rule());
        assertEquals(ControlState.SUSPENDED, control.read("a"));
    }

    @Test
    void testConsecutiveDenialsSignalCounted() {
        String yaml = base("read_api", "read").replace(
            "limits: {}",
            "limits:\n  signal_thresholds:\n    consecutive_denials: 2");
        PolicySnapshot policy = policy(yaml);
        GovernanceGateway gateway = new GovernanceGateway(policy);
        RunContext context = new RunContext("run-1", policy);

        gateway.check(context, "ghost", Map.of());
        gateway.check(context, "ghost", Map.of());

        assertEquals(2, context.signalCount("consecutive_denials"));
    }

    @Test
    void testFailureSignalResetsOnSuccess() {
        PolicySnapshot policy = policy(base("read_api", "read"));
        RunContext context = new RunContext("run-1", policy);

        context.recordFailure();
        context.recordFailure();
        assertEquals(2, context.signalCount("consecutive_failures"));

        context.recordSuccess();
        assertEquals(0, context.signalCount("consecutive_failures"));
    }

    private PolicySnapshot conditionalPolicy() {
        String yaml = """
            agent_id: a
            version: 1.0.0
            approved_by: owner
            business_intent: intent
            owners:
              accountable: a
              technical: b
            tools:
              - name: read_api
                capability: read
                idempotent: true
                outputs:
                  - name: hit
                    from: metadata
                    path: hit
              - name: aml
                capability: write
                idempotent: true
            workflow:
              steps:
                - id: collect
                  tools: [read_api]
                - id: check
                  if: ${{ steps.collect.outputs.hit == 'true' }}
                  tools: [aml]
            limits: {}
            """;
        return policy(yaml);
    }

    @Test
    void testConditionTrueAllowsNextStep() {
        PolicySnapshot policy = conditionalPolicy();
        GovernanceGateway gateway = new GovernanceGateway(policy);
        RunContext context = new RunContext("run-1", policy);

        assertTrue(gateway.check(context, "read_api", Map.of()).allowed());
        gateway.recordResult(context, "read_api", true, Map.of("hit", "true"), null);

        assertTrue(gateway.check(context, "aml", Map.of()).allowed());
    }

    @Test
    void testConditionFalseSkipsStep() {
        PolicySnapshot policy = conditionalPolicy();
        GovernanceGateway gateway = new GovernanceGateway(policy);
        RunContext context = new RunContext("run-1", policy);

        assertTrue(gateway.check(context, "read_api", Map.of()).allowed());
        gateway.recordResult(context, "read_api", true, Map.of("hit", "false"), null);

        Decision denied = gateway.check(context, "aml", Map.of());

        assertFalse(denied.allowed());
        assertEquals("step", denied.rule());
        assertEquals("skipped", context.outcome("check"));
        assertEquals(2, context.cursor());
    }

    @Test
    void testUnresolvedConditionSkipsAndSignals() {
        PolicySnapshot policy = conditionalPolicy();
        GovernanceGateway gateway = new GovernanceGateway(policy);
        RunContext context = new RunContext("run-1", policy);

        assertTrue(gateway.check(context, "read_api", Map.of()).allowed());
        // No outputs recorded -> the condition cannot be resolved.
        gateway.recordResult(context, "read_api", true, Map.of(), null);

        Decision denied = gateway.check(context, "aml", Map.of());

        assertFalse(denied.allowed());
        assertEquals(1, context.signalCount("guard_unresolved"));
        assertEquals("skipped", context.outcome("check"));
    }

    private PolicySnapshot stepSignalPolicy() {
        String yaml = """
            agent_id: a
            version: 1.0.0
            approved_by: owner
            business_intent: intent
            owners:
              accountable: a
              technical: b
            tools:
              - name: read_api
                capability: read
                idempotent: true
              - name: aml
                capability: write
                idempotent: true
            workflow:
              steps:
                - id: collect
                  tools: [read_api]
                - id: check
                  tools: [aml]
            limits:
              signal_thresholds:
                out_of_scope_attempts: 1
            """;
        return policy(yaml);
    }

    @Test
    void testSignalEnqueuesReview() {
        PolicySnapshot policy = stepSignalPolicy();
        RecordingSink sink = new RecordingSink();
        GovernanceGateway gateway = new GovernanceGateway(
            policy, "a", null, null, null, sink);
        RunContext context = new RunContext("run-1", policy);

        gateway.check(context, "ghost", Map.of());

        assertEquals(1, sink.count);
        assertTrue(sink.source.contains("out_of_scope_attempts"));
    }

    @Test
    void testReviewUnavailableIsLogged() throws Exception {
        PolicySnapshot policy = stepSignalPolicy();
        GovernanceEventLog events = new GovernanceEventLog(dir.resolve("audit"));
        GovernanceGateway gateway = new GovernanceGateway(
            policy, "a", null, null, events, null);
        RunContext context = new RunContext("run-1", policy);

        gateway.check(context, "ghost", Map.of());

        Path log = Files.walk(dir.resolve("audit"))
            .filter(p -> p.toString().endsWith(".jsonl"))
            .findFirst().orElseThrow();
        assertTrue(Files.readString(log).contains("review_unavailable"));
    }

    static class RecordingSink implements ReviewSink {
        int count;
        String source;

        @Override
        public void enqueue(String source, String message, Map<String, Object> metadata) {
            this.count++;
            this.source = source;
        }
    }
}
