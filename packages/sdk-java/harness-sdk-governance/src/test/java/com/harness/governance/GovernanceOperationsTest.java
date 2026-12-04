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
}
