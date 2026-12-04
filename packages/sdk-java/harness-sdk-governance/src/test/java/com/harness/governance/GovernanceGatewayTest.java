package com.harness.governance;

import static org.junit.jupiter.api.Assertions.*;

import java.util.List;
import java.util.Map;

import org.junit.jupiter.api.Test;
import org.yaml.snakeyaml.Yaml;

class GovernanceGatewayTest {

    @SuppressWarnings("unchecked")
    private PolicySnapshot policy(String yaml) {
        GovernanceBlock block = GovernanceParser.parse(
            (Map<String, Object>) new Yaml().load(yaml));
        return PolicyCompiler.compile(List.of(block));
    }

    private String base() {
        return """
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
              - name: note
                capability: write
                idempotent: true
            workflow:
              shared_tools: [note]
              steps:
                - id: collect
                  tools: [read_api]
                - id: check
                  tools: [aml]
            limits: {}
            """;
    }

    @Test
    void testWhitelistDenied() {
        PolicySnapshot policy = policy(base());
        GovernanceGateway gateway = new GovernanceGateway(policy);
        RunContext context = new RunContext("r", policy);

        Decision decision = gateway.check(context, "ghost", Map.of());

        assertFalse(decision.allowed());
        assertEquals("whitelist", decision.rule());
    }

    @Test
    void testStepJumpDeniedThenAllowedAfterCompletion() {
        PolicySnapshot policy = policy(base());
        GovernanceGateway gateway = new GovernanceGateway(policy);
        RunContext context = new RunContext("r", policy);

        Decision jump = gateway.check(context, "aml", Map.of());
        assertFalse(jump.allowed());
        assertEquals("step", jump.rule());

        assertTrue(gateway.check(context, "read_api", Map.of()).allowed());
        gateway.recordResult(context, "read_api", true);
        assertEquals(1, context.cursor());

        assertTrue(gateway.check(context, "aml", Map.of()).allowed());
    }

    @Test
    void testSharedToolAllowedAnytime() {
        PolicySnapshot policy = policy(base());
        GovernanceGateway gateway = new GovernanceGateway(policy);
        RunContext context = new RunContext("r", policy);

        Decision decision = gateway.check(context, "note", Map.of());

        assertTrue(decision.allowed());
        assertEquals("shared tool", decision.reason());
    }

    @Test
    void testToolCallLimitEnforced() {
        String yaml = base().replace("limits: {}", "limits:\n  max_tool_calls_per_run: 1");
        PolicySnapshot policy = policy(yaml);
        GovernanceGateway gateway = new GovernanceGateway(policy);
        RunContext context = new RunContext("r", policy);

        assertTrue(gateway.check(context, "read_api", Map.of()).allowed());
        Decision second = gateway.check(context, "read_api", Map.of());

        assertFalse(second.allowed());
        assertEquals("limit", second.rule());
    }

    @Test
    void testPaymentToolDeniedUntilApprovalImplemented() {
        String yaml = base().replace(
            "  - name: aml\n    capability: write",
            "  - name: aml\n    capability: payment");
        PolicySnapshot policy = policy(yaml);
        GovernanceGateway gateway = new GovernanceGateway(policy);
        RunContext context = new RunContext("r", policy);

        Decision decision = gateway.check(context, "aml", Map.of());

        assertFalse(decision.allowed());
        assertEquals("approval", decision.rule());
    }

    @Test
    void testNonIdempotentReentryDenied() {
        String yaml = base()
            .replace("  - name: aml\n    capability: write\n    idempotent: true",
                "  - name: aml\n    capability: write\n    idempotent: false");
        PolicySnapshot policy = policy(yaml);
        GovernanceGateway gateway = new GovernanceGateway(policy);
        RunContext context = new RunContext("r", policy);

        gateway.recordResult(context, "read_api", true);
        assertTrue(gateway.check(context, "aml", Map.of()).allowed());
        gateway.recordResult(context, "aml", true);
        assertEquals(2, context.cursor());

        Decision reentry = gateway.check(context, "aml", Map.of());

        assertFalse(reentry.allowed());
        assertEquals("reentry", reentry.rule());
    }
}
