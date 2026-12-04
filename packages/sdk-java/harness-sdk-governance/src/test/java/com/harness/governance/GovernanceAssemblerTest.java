package com.harness.governance;

import static org.junit.jupiter.api.Assertions.*;

import java.util.List;
import java.util.Map;
import java.util.Set;

import org.junit.jupiter.api.Test;
import org.yaml.snakeyaml.Yaml;

import com.harness.skills.Skill;
import com.harness.skills.SkillMetadata;

class GovernanceAssemblerTest {

    @SuppressWarnings("unchecked")
    private Skill skill(String name, List<String> allowed, String governanceYaml) {
        Map<String, Object> governance =
            (Map<String, Object>) new Yaml().load(governanceYaml);
        SkillMetadata metadata = new SkillMetadata(
            name, "1.0", List.of(), allowed, List.of(), true);
        return new Skill(name, metadata, "body", null, governance);
    }

    private String baseGovernance() {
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
            limits:
              max_tool_calls_per_run: 40
            approval_required_for: [check]
            """;
    }

    @Test
    void testSingleBlockAssembles() {
        Skill skill = skill("s1", List.of("read_api", "aml", "note"), baseGovernance());

        GovernanceSetup setup = GovernanceAssembler.assemble(
            List.of(skill), "a", Set.of("read_api", "aml", "note"));

        assertNotNull(setup.policy(), setup.errors().toString());
        assertEquals(Set.of("read_api", "aml", "note"), setup.policy().toolNames());
        assertEquals(40, setup.policy().limits().maxToolCallsPerRun());
        assertTrue(setup.policy().requiresApproval("aml"));
    }

    @Test
    void testAgentIdMismatchFailsClosed() {
        Skill skill = skill("s1", List.of("read_api", "aml", "note"), baseGovernance());

        GovernanceSetup setup = GovernanceAssembler.assemble(
            List.of(skill), "other", Set.of("read_api", "aml", "note"));

        assertNull(setup.policy());
        assertFalse(setup.errors().isEmpty());
    }

    @Test
    void testInvalidBlockFailsClosed() {
        Skill skill = skill("s1", List.of("read_api"), baseGovernance());

        GovernanceSetup setup = GovernanceAssembler.assemble(
            List.of(skill), "a", Set.of("read_api", "aml", "note"));

        assertNull(setup.policy());
        assertTrue(setup.errors().stream().anyMatch(e -> e.contains("rule 29")));
    }

    @Test
    void testMultipleBlocksMerge() {
        Skill first = skill("s1", List.of("read_api", "aml", "note"), baseGovernance());
        String secondYaml = baseGovernance()
            .replace("max_tool_calls_per_run: 40", "max_tool_calls_per_run: 10");
        Skill second = skill("s2", List.of("read_api", "aml", "note"), secondYaml);

        GovernanceSetup setup = GovernanceAssembler.assemble(
            List.of(first, second), "a", Set.of("read_api", "aml", "note"));

        assertNotNull(setup.policy(), setup.errors().toString());
        assertEquals(Set.of("read_api", "aml", "note"), setup.policy().toolNames());
        assertEquals(10, setup.policy().limits().maxToolCallsPerRun());
        assertEquals(List.of("check"), setup.policy().approvalRequiredFor());
    }
}
