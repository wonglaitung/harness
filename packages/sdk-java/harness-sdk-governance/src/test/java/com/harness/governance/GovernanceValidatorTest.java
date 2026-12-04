package com.harness.governance;

import static org.junit.jupiter.api.Assertions.*;

import java.util.Map;
import java.util.Set;

import org.junit.jupiter.api.Test;
import org.yaml.snakeyaml.Yaml;

class GovernanceValidatorTest {

    @SuppressWarnings("unchecked")
    private GovernanceBlock block(String yaml) {
        return GovernanceParser.parse((Map<String, Object>) new Yaml().load(yaml));
    }

    private boolean hasRule(ValidationResult result, int rule) {
        return result.errors().stream().anyMatch(error -> error.rule() == rule);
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
            material: false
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
    void testValidBlockPasses() {
        ValidationResult result = GovernanceValidator.validate(block(base()));

        assertTrue(result.ok(), result.messages().toString());
    }

    @Test
    void testPaymentRequiresApproval() {
        String yaml = base().replace(
            "  - name: aml\n    capability: write",
            "  - name: aml\n    capability: payment");

        ValidationResult result = GovernanceValidator.validate(block(yaml));

        assertTrue(hasRule(result, 20), result.messages().toString());
    }

    @Test
    void testSharedToolMustBeIdempotent() {
        String yaml = base().replace(
            "  - name: note\n    capability: write\n    idempotent: true",
            "  - name: note\n    capability: write\n    idempotent: false");

        ValidationResult result = GovernanceValidator.validate(block(yaml));

        assertTrue(hasRule(result, 22), result.messages().toString());
    }

    @Test
    void testUnownedWhitelistTool() {
        String yaml = base().replace(
            "  - name: note\n    capability: write\n    idempotent: true\n",
            "  - name: note\n    capability: write\n    idempotent: true\n"
                + "  - name: orphan\n    capability: read\n    idempotent: true\n");

        ValidationResult result = GovernanceValidator.validate(block(yaml));

        assertTrue(hasRule(result, 28), result.messages().toString());
    }

    @Test
    void testStepToolMustBeWhitelisted() {
        String yaml = base().replace("tools: [read_api]", "tools: [ghost]");

        ValidationResult result = GovernanceValidator.validate(block(yaml));

        assertTrue(hasRule(result, 27), result.messages().toString());
    }

    @Test
    void testDuplicateStepId() {
        String yaml = base().replace(
            "    - id: check\n      tools: [aml]",
            "    - id: collect\n      tools: [aml]");

        ValidationResult result = GovernanceValidator.validate(block(yaml));

        assertTrue(hasRule(result, 8), result.messages().toString());
    }

    @Test
    void testMaterialRequiresWorkflow() {
        String yaml = base()
            .replace("material: false", "material: true")
            .replace("workflow:\n  shared_tools: [note]\n  steps:\n"
                + "    - id: collect\n      tools: [read_api]\n"
                + "    - id: check\n      tools: [aml]",
                "workflow:\n  steps: []");

        ValidationResult result = GovernanceValidator.validate(block(yaml));

        assertTrue(hasRule(result, 24), result.messages().toString());
    }

    @Test
    void testPlaceholderRejected() {
        String yaml = base().replace("approved_by: owner", "approved_by: TODO");

        ValidationResult result = GovernanceValidator.validate(block(yaml));

        assertTrue(hasRule(result, 26), result.messages().toString());
    }

    @Test
    void testGovernanceToolsSubsetOfSkillAllowed() {
        ValidationResult result = GovernanceValidator.validate(
            block(base()), Set.of("read_api"), null);

        assertTrue(hasRule(result, 29), result.messages().toString());
    }
}
