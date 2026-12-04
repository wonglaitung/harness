package com.harness.governance;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;

import com.harness.skills.Skill;

/**
 * Assembles governance blocks from skills into one {@link PolicySnapshot}.
 *
 * <p>Only blocks whose {@code agent_id} matches the deployment identity take
 * part. Any parse/validation error is collected; if no usable block remains the
 * result is fail-closed ({@code policy == null}).</p>
 */
public final class GovernanceAssembler {

    private GovernanceAssembler() {
    }

    public static GovernanceSetup assemble(List<Skill> skills,
                                           String agentId,
                                           Set<String> knownToolNames) {
        if (agentId == null || agentId.isBlank()) {
            return new GovernanceSetup(null,
                List.of("governance agent_id is required"), List.of(), Map.of());
        }

        List<String> errors = new ArrayList<>();
        List<GovernanceBlock> blocks = new ArrayList<>();
        Map<String, String> skillAgents = new LinkedHashMap<>();

        for (Skill skill : skills) {
            if (skill.governance() == null) {
                continue;
            }
            GovernanceBlock block;
            try {
                block = GovernanceParser.parse(skill.governance());
            } catch (GovernanceError e) {
                errors.add("skill `" + skill.name() + "` governance parse failed: "
                    + e.getMessage());
                continue;
            }
            if (!agentId.equals(block.agentId())) {
                continue;
            }

            Set<String> allowedTools = null;
            if (skill.metadata() != null && skill.metadata().tools() != null
                    && !skill.metadata().tools().isEmpty()) {
                allowedTools = new HashSet<>(skill.metadata().tools());
            }
            ValidationResult result = GovernanceValidator.validate(
                block, allowedTools, knownToolNames);
            if (!result.ok()) {
                for (String message : result.messages()) {
                    errors.add("skill `" + skill.name() + "` validation failed: "
                        + message);
                }
                continue;
            }
            blocks.add(block);
            skillAgents.put(skill.name(), block.agentId());
        }

        if (blocks.isEmpty()) {
            if (errors.isEmpty()) {
                errors.add("no usable governance block for agent_id `"
                    + agentId + "`");
            }
            return new GovernanceSetup(null, List.copyOf(errors), List.of(), Map.of());
        }

        try {
            PolicySnapshot policy = PolicyCompiler.compile(blocks);
            return new GovernanceSetup(policy, List.copyOf(errors),
                List.copyOf(blocks), skillAgents);
        } catch (GovernanceError e) {
            errors.add("governance compile failed: " + e.getMessage());
            return new GovernanceSetup(null, List.copyOf(errors), List.of(), Map.of());
        }
    }
}
