package com.harness.governance;

import static org.junit.jupiter.api.Assertions.*;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Map;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

class GovernanceCliTest {

    @TempDir
    Path dir;

    private Path skillFile(String governance) throws Exception {
        Path file = dir.resolve("skill.md");
        String content = "---\n"
            + "name: test-skill\n"
            + "description: Test\n"
            + "tools:\n"
            + "  allowed: [read_api]\n"
            + governance
            + "---\n"
            + "body\n";
        Files.writeString(file, content);
        return file;
    }

    private String validBlock() {
        return """
            governance:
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
                    tools: [read_api]
              limits: {}
            """;
    }

    @Test
    void testCheckValidAndInvalid() throws Exception {
        Path valid = skillFile(validBlock());
        assertEquals(0, GovernanceCli.main(new String[]{
            "check", valid.toString(), "--agent-id", "a"}));

        Path invalid = skillFile(validBlock().replace("capability: read",
            "capability: admin"));
        assertEquals(1, GovernanceCli.main(new String[]{"check", invalid.toString()}));
    }

    @Test
    void testControlAndStatus() {
        Path controlDir = dir.resolve("control-root");

        assertEquals(0, GovernanceCli.main(new String[]{
            "suspend", "agent-x", "--dir", controlDir.toString(),
            "--reason", "maintenance"}));
        ControlPlane control = new ControlPlane(controlDir.resolve("control"));
        assertEquals(ControlState.SUSPENDED, control.read("agent-x"));

        assertEquals(0, GovernanceCli.main(new String[]{
            "resume", "agent-x", "--dir", controlDir.toString()}));
        assertEquals(ControlState.ACTIVE, control.read("agent-x"));
    }

    @Test
    void testApproveRequest() {
        Path root = dir.resolve("approval-root");
        ApprovalManager manager = new ApprovalManager(root.resolve("approvals"));
        String hash = ArgsHash.of(Map.of("amount", 10));
        String id = manager.request("a", "pay", hash);

        assertEquals(0, GovernanceCli.main(new String[]{
            "approve", id, "--dir", root.toString(), "--actor", "ops"}));

        assertTrue(manager.isApproved("a", "pay", hash));
    }

    @Test
    void testInitDryRunDoesNotWrite() throws Exception {
        Path file = dir.resolve("plain.md");
        String original = """
            ---
            name: plain
            description: Plain
            tools:
              allowed: [read_api]
            ---
            body
            """;
        Files.writeString(file, original);

        assertEquals(0, GovernanceCli.main(new String[]{
            "init", file.toString(), "--dry-run"}));
        assertEquals(original, Files.readString(file));
    }
}
