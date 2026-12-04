package com.harness.governance;

import static org.junit.jupiter.api.Assertions.*;

import java.util.List;
import java.util.Map;

import org.junit.jupiter.api.Test;
import org.yaml.snakeyaml.Yaml;

class GovernanceParserTest {

    @SuppressWarnings("unchecked")
    private Map<String, Object> yaml(String text) {
        return (Map<String, Object>) new Yaml().load(text);
    }

    @Test
    void testParseFullBlock() {
        GovernanceBlock block = GovernanceParser.parse(yaml("""
            agent_id: credit-paper-assembler
            version: 1.2.0
            approved_by: "PR #1284"
            business_intent: assemble credit paper
            owners:
              accountable: Head of Credit Risk
              technical: DevOps Lead A
            material: true
            tools:
              - name: read_api
                capability: read
                idempotent: true
              - name: aml
                capability: write
                idempotent: true
                outputs:
                  - name: aml_hit
                    from: metadata
                    path: aml_hit
            workflow:
              shared_tools: [note_logger]
              steps:
                - id: collect
                  tools: [read_api]
                - id: check
                  tools: [aml]
                  timeout-minutes: 5
            limits:
              max_tool_calls_per_run: 40
              signal_thresholds:
                consecutive_failures: 3
            approval_required_for: [check]
            intervention:
              kill_switch: file
              fallback: manual_review
            """));

        assertEquals("credit-paper-assembler", block.agentId());
        assertEquals("1.2.0", block.version());
        assertEquals("Head of Credit Risk", block.ownersAccountable());
        assertTrue(block.material());
        assertEquals(2, block.tools().size());
        assertEquals("read", block.toolByName("read_api").capability());
        assertEquals(1, block.toolByName("aml").outputs().size());
        assertEquals("aml_hit", block.toolByName("aml").outputs().get(0).name());
        assertEquals(List.of("note_logger"), block.workflow().sharedTools());
        assertEquals(2, block.workflow().steps().size());
        assertEquals(5, block.workflow().stepById("check").timeoutMinutes());
        assertEquals(40, block.limits().maxToolCallsPerRun());
        assertEquals(3, block.limits().signalThresholds().get("consecutive_failures"));
        assertEquals(List.of("check"), block.approvalRequiredFor());
        assertEquals("manual_review", block.interventionFallback());
    }

    @Test
    void testMissingCapabilityThrows() {
        assertThrows(GovernanceError.class, () -> GovernanceParser.parse(yaml("""
            agent_id: a
            version: 1.0.0
            approved_by: owner
            business_intent: intent
            owners:
              accountable: a
              technical: b
            tools:
              - name: read_api
                idempotent: true
            limits: {}
            """)));
    }

    @Test
    void testUnknownFieldThrows() {
        assertThrows(GovernanceError.class, () -> GovernanceParser.parse(yaml("""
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
                typo: true
            limits: {}
            """)));
    }

    @Test
    void testInvalidCapabilityThrows() {
        assertThrows(GovernanceError.class, () -> GovernanceParser.parse(yaml("""
            agent_id: a
            version: 1.0.0
            approved_by: owner
            business_intent: intent
            owners:
              accountable: a
              technical: b
            tools:
              - name: read_api
                capability: admin
                idempotent: true
            limits: {}
            """)));
    }

    @Test
    void testStepWithoutToolsThrows() {
        assertThrows(GovernanceError.class, () -> GovernanceParser.parse(yaml("""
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
            workflow:
              steps:
                - id: collect
                  tools: []
            limits: {}
            """)));
    }
}
