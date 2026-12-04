package com.harness.skills;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import java.util.function.Predicate;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

/**
 * Skill injector for system prompts.
 *
 * Injects relevant skills into the system prompt based on:
 * - User input matching
 * - Currently active skills
 *
 * Example:
 * <pre>
 * SkillRegistry registry = new SkillRegistry();
 * SkillInjector injector = new SkillInjector(registry);
 * String enhancedPrompt = injector.injectSkills(systemPrompt, userInput);
 * </pre>
 */
public class SkillInjector {

    private static final Logger logger = LoggerFactory.getLogger(SkillInjector.class);

    private final SkillRegistry registry;
    private final InjectionConfig config;

    public SkillInjector(SkillRegistry registry) {
        this(registry, InjectionConfig.defaults());
    }

    public SkillInjector(SkillRegistry registry, InjectionConfig config) {
        this.registry = registry;
        this.config = config;
    }

    /**
     * Select the skills injected for this turn (active + matched, capped).
     *
     * <p>Single source of truth shared by prompt injection and model-visible
     * tool filtering, so both always agree.</p>
     */
    public List<Skill> selectSkills(String userInput) {
        List<Skill> matchingSkills = registry.findMatchingSkills(userInput != null ? userInput : "");
        List<Skill> activeSkills = registry.getActiveSkills();

        Set<String> seen = new HashSet<>();
        List<Skill> allSkills = new ArrayList<>();
        for (Skill s : matchingSkills) {
            if (seen.add(s.name())) {
                allSkills.add(s);
            }
        }
        for (Skill s : activeSkills) {
            if (seen.add(s.name())) {
                allSkills.add(s);
            }
        }

        if (allSkills.size() > config.maxSkillsPerPrompt()) {
            allSkills = new ArrayList<>(allSkills.subList(0, config.maxSkillsPerPrompt()));
        }
        return allSkills;
    }

    /**
     * Inject skills into system prompt.
     *
     * @param systemPrompt Original system prompt
     * @param userInput    User's input text
     * @return System prompt with skills injected
     */
    public String injectSkills(String systemPrompt, String userInput) {
        return injectSkills(systemPrompt, userInput, null);
    }

    /**
     * Inject skills into system prompt.
     *
     * @param systemPrompt Original system prompt
     * @param userInput    User's input text
     * @param context      Optional context dictionary
     * @return System prompt with skills injected
     */
    public String injectSkills(String systemPrompt, String userInput, java.util.Map<String, Object> context) {
        List<Skill> allSkills = selectSkills(userInput);

        if (allSkills.isEmpty()) {
            logger.debug("No skills matched for input: {}", userInput.substring(0, Math.min(50, userInput.length())));
            return systemPrompt;
        }

        logger.info("Injecting {} skills: {}", allSkills.size(),
            allSkills.stream().map(Skill::name).toList());

        // Build skill prompts
        List<String> skillPrompts = new ArrayList<>();
        for (Skill skill : allSkills) {
            String skillPrompt = formatSkill(skill);

            // Check length and log warning if too long (but don't truncate)
            int skillLen = skillPrompt.length();
            if (config.warnSkillLength() > 0 && skillLen > config.warnSkillLength()) {
                logger.warn(
                    "Skill '{}' is {} chars (>{}). Consider shortening for better LLM performance.",
                    skill.name(), skillLen, config.warnSkillLength()
                );
            }

            // Only truncate if maxSkillLength is explicitly set (> 0)
            if (config.maxSkillLength() > 0 && skillLen > config.maxSkillLength()) {
                skillPrompt = skillPrompt.substring(0, config.maxSkillLength()) + "\n...[truncated]";
                logger.warn(
                    "Skill '{}' truncated from {} to {} chars",
                    skill.name(), skillLen, config.maxSkillLength()
                );
            }

            skillPrompts.add(skillPrompt);
        }

        String combinedSkills = String.join(config.skillSeparator(), skillPrompts);

        // Inject based on method
        return switch (config.injectMethod()) {
            case "prepend" -> combinedSkills + config.skillSeparator() + systemPrompt;
            case "section" -> systemPrompt + "\n\n# Active Skills\n\n" + combinedSkills;
            default -> systemPrompt + config.skillSeparator() + combinedSkills; // append
        };
    }

    /**
     * Format a skill for injection.
     *
     * Adds skill directory path info so LLM knows where to find skill scripts.
     */
    private String formatSkill(Skill skill) {
        StringBuilder sb = new StringBuilder();
        sb.append("## Skill: ").append(skill.name()).append("\n\n");
        sb.append(skill.description()).append("\n");

        // Add skill directory path info (industry standard approach)
        if (skill.filePath() != null) {
            java.nio.file.Path skillDir = skill.filePath().getParent();
            sb.append("\n**Skill Directory**: `").append(skillDir).append("`\n");
        }

        if (skill.metadata() != null && skill.metadata().tools() != null && !skill.metadata().tools().isEmpty()) {
            sb.append("\n### Available Tools\n");
            sb.append(String.join(", ", skill.metadata().tools()));
        }

        sb.append("\n\n").append(skill.content());
        return sb.toString();
    }

    /**
     * Get a filter for model-visible tools.
     *
     * <p>Mirrors the skills injected this turn: a tool must be allowed by every
     * selected skill. No selected skills means no narrowing. This is an
     * exposure filter, not authorization.</p>
     */
    public Predicate<String> getToolFilter(String userInput) {
        List<Skill> skills = selectSkills(userInput);
        if (skills.isEmpty()) {
            return toolName -> true;
        }
        return toolName -> registry.isToolAllowedBy(skills, toolName);
    }

    /**
     * Get preview of what would be injected.
     *
     * @param systemPrompt Original system prompt
     * @param userInput    User's input text
     * @return Dictionary with injection details
     */
    public InjectionPreview getInjectionPreview(String systemPrompt, String userInput) {
        List<Skill> matching = registry.findMatchingSkills(userInput);
        List<Skill> active = registry.getActiveSkills();
        List<Skill> selected = selectSkills(userInput);
        String injected = injectSkills(systemPrompt, userInput);

        return new InjectionPreview(
            matching.stream().map(Skill::name).toList(),
            active.stream().map(Skill::name).toList(),
            selected.size(),
            selected.stream().map(Skill::name).toList(),
            systemPrompt.length(),
            injected.length()
        );
    }

    /**
     * Preview of skill injection.
     */
    public record InjectionPreview(
        List<String> matchingSkills,
        List<String> activeSkills,
        int totalToInject,
        List<String> skillNames,
        int originalPromptLength,
        int estimatedInjectedLength
    ) {}
}
