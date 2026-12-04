package com.harness.governance;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Set;

import com.harness.skills.Skill;

/**
 * Minimal governance CLI.
 *
 * <pre>
 * java ... com.harness.governance.GovernanceCli check &lt;skill.md&gt;
 * java ... GovernanceCli approve &lt;request-id&gt; [--actor a] [--reason r]
 * java ... GovernanceCli reject  &lt;request-id&gt; [--actor a] [--reason r]
 * java ... GovernanceCli suspend &lt;agent-id&gt; [--reason r]
 * java ... GovernanceCli resume  &lt;agent-id&gt;
 * java ... GovernanceCli status  &lt;agent-id&gt;
 * java ... GovernanceCli init    &lt;skill.md&gt; [--agent-id a] [--dry-run]
 * </pre>
 *
 * <p>State root defaults to {@code ~/.harness}; override with
 * {@code -Dharness.governance.dir=...} or {@code --dir ...}.</p>
 */
public final class GovernanceCli {

    private GovernanceCli() {
    }

    public static int main(String[] args) {
        if (args.length == 0) {
            usage();
            return 0;
        }
        String command = args[0];
        try {
            return switch (command) {
                case "check" -> check(args);
                case "approve" -> decide(args, true);
                case "reject" -> decide(args, false);
                case "suspend" -> control(args, ControlState.SUSPENDED);
                case "resume" -> control(args, ControlState.ACTIVE);
                case "status" -> status(args);
                case "init" -> init(args);
                default -> {
                    usage();
                    yield 0;
                }
            };
        } catch (Exception e) {
            System.err.println("error: " + e.getMessage());
            return 1;
        }
    }

    private static int check(String[] args) throws IOException {
        String path = positional(args, 1);
        if (path == null) {
            System.err.println("usage: check <skill.md>");
            return 2;
        }
        String agentId = option(args, "--agent-id");
        Set<String> known = splitCsv(option(args, "--known-tools"));

        Skill skill = Skill.fromFile(Path.of(path));
        if (skill.governance() == null) {
            System.err.println(path + ": no governance block");
            return 1;
        }
        GovernanceBlock block = GovernanceParser.parse(skill.governance());
        if (agentId != null && !agentId.equals(block.agentId())) {
            System.err.println("agent_id mismatch: block=" + block.agentId()
                + " expected=" + agentId);
            return 1;
        }

        Set<String> allowed = null;
        if (skill.metadata() != null && skill.metadata().tools() != null
                && !skill.metadata().tools().isEmpty()) {
            allowed = new HashSet<>(skill.metadata().tools());
        }
        ValidationResult result = GovernanceValidator.validate(block, allowed, known);
        if (result.ok()) {
            System.out.println(path + ": OK ("
                + block.tools().size() + " tools, "
                + block.workflow().steps().size() + " steps)");
            return 0;
        }
        for (String message : result.messages()) {
            System.out.println(path + ": " + message);
        }
        return 1;
    }

    private static int decide(String[] args, boolean approved) {
        String requestId = positional(args, 1);
        if (requestId == null) {
            System.err.println("usage: " + (approved ? "approve" : "reject")
                + " <request-id>");
            return 2;
        }
        ApprovalManager manager = new ApprovalManager(base(args).resolve("approvals"));
        boolean ok = manager.decide(requestId, approved,
            option(args, "--actor"), option(args, "--reason"));
        if (!ok) {
            System.err.println("approval not found: " + requestId);
            return 1;
        }
        System.out.println((approved ? "approved " : "rejected ") + requestId);
        return 0;
    }

    private static int control(String[] args, ControlState state) {
        String agentId = positional(args, 1);
        if (agentId == null) {
            System.err.println("usage: " + state.name().toLowerCase() + " <agent-id>");
            return 2;
        }
        ControlPlane control = new ControlPlane(base(args).resolve("control"));
        control.write(agentId, state, option(args, "--reason"));
        System.out.println(agentId + ": " + state.name().toLowerCase());
        return 0;
    }

    private static int status(String[] args) {
        String agentId = positional(args, 1);
        if (agentId == null) {
            System.err.println("usage: status <agent-id>");
            return 2;
        }
        ControlPlane control = new ControlPlane(base(args).resolve("control"));
        ControlState state = control.read(agentId);
        String reason = control.readReason(agentId);
        System.out.println(agentId + ": " + state.name().toLowerCase()
            + (reason.isEmpty() ? "" : " (" + reason + ")"));
        return 0;
    }

    private static int init(String[] args) throws IOException {
        String path = positional(args, 1);
        if (path == null) {
            System.err.println("usage: init <skill.md> [--agent-id a] [--dry-run]");
            return 2;
        }
        Path file = Path.of(path);
        String content = Files.readString(file);
        Skill skill = Skill.fromFile(file);
        if (skill.governance() != null) {
            System.out.println(path + ": governance block already exists");
            return 0;
        }

        String agentId = option(args, "--agent-id");
        if (agentId == null || agentId.isBlank()) {
            agentId = skill.name();
        }
        String block = skeleton(agentId, skill.metadata().tools());
        String updated = insertBeforeFrontmatterEnd(content, block);

        if (hasFlag(args, "--dry-run")) {
            System.out.println("--- " + path + " ---");
            System.out.println(block);
            return 0;
        }
        Files.writeString(file, updated);
        System.out.println(path + ": governance block written");
        System.out.println("fill TODO fields, then run: check " + path);
        return 0;
    }

    private static String skeleton(String agentId, List<String> tools) {
        List<String> names = tools == null || tools.isEmpty()
            ? List.of("TODO_tool_name") : tools;
        StringBuilder sb = new StringBuilder();
        sb.append("governance:\n");
        sb.append("  agent_id: ").append(agentId).append('\n');
        sb.append("  version: 0.1.0\n");
        sb.append("  approved_by: TODO\n");
        sb.append("  business_intent: TODO\n");
        sb.append("  owners:\n");
        sb.append("    accountable: TODO\n");
        sb.append("    technical: TODO\n");
        sb.append("  material: false\n");
        sb.append("  tools:\n");
        for (String name : names) {
            sb.append("    - name: ").append(name).append('\n');
            sb.append("      capability: TODO\n");
            sb.append("      idempotent: TODO\n");
        }
        sb.append("  workflow:\n");
        sb.append("    steps:\n");
        sb.append("      - id: step_1\n");
        sb.append("        tools: [").append(String.join(", ", names)).append("]\n");
        sb.append("  limits:\n");
        sb.append("    max_tool_calls_per_run: 50\n");
        sb.append("    max_calls_per_minute: 20\n");
        sb.append("    max_tokens_per_run: 200000\n");
        return sb.toString();
    }

    private static String insertBeforeFrontmatterEnd(String content, String block) {
        if (!content.startsWith("---")) {
            throw new GovernanceError("skill has no frontmatter");
        }
        int end = content.indexOf("\n---", 3);
        if (end < 0) {
            throw new GovernanceError("skill frontmatter is not closed");
        }
        return content.substring(0, end + 1) + block + content.substring(end + 1);
    }

    private static Path base(String[] args) {
        String override = option(args, "--dir");
        if (override != null) {
            return Path.of(override);
        }
        return Path.of(System.getProperty("harness.governance.dir",
            Path.of(System.getProperty("user.home"), ".harness").toString()));
    }

    private static String positional(String[] args, int index) {
        int seen = 0;
        for (int i = 1; i < args.length; i++) {
            if (args[i].startsWith("--")) {
                if (!args[i].contains("=")) {
                    i++; // skip option value
                }
                continue;
            }
            if (seen++ == index - 1) {
                return args[i];
            }
        }
        return null;
    }

    private static String option(String[] args, String name) {
        for (int i = 1; i < args.length; i++) {
            if (args[i].equals(name) && i + 1 < args.length) {
                return args[i + 1];
            }
            if (args[i].startsWith(name + "=")) {
                return args[i].substring(name.length() + 1);
            }
        }
        return null;
    }

    private static boolean hasFlag(String[] args, String name) {
        for (String arg : args) {
            if (arg.equals(name)) {
                return true;
            }
        }
        return false;
    }

    private static Set<String> splitCsv(String value) {
        if (value == null || value.isBlank()) {
            return null;
        }
        Set<String> result = new HashSet<>();
        for (String part : value.split(",")) {
            if (!part.isBlank()) {
                result.add(part.trim());
            }
        }
        return result;
    }

    private static void usage() {
        System.out.println("Usage: GovernanceCli <command>");
        System.out.println("  check <skill.md> [--agent-id a] [--known-tools a,b]");
        System.out.println("  approve|reject <request-id> [--actor a] [--reason r]");
        System.out.println("  suspend <agent-id> [--reason r]");
        System.out.println("  resume  <agent-id>");
        System.out.println("  status  <agent-id>");
        System.out.println("  init    <skill.md> [--agent-id a] [--dry-run]");
        System.out.println("  global: --dir <root> (default ~/.harness)");
    }
}
