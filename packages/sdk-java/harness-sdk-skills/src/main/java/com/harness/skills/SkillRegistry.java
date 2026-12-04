package com.harness.skills;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.regex.Pattern;
import java.util.regex.PatternSyntaxException;
import java.util.Set;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.util.concurrent.ConcurrentHashMap;

/**
 * Skill registry - manages skill files.
 *
 * Skills are markdown files that define domain-specific knowledge:
 * - Tool selection criteria
 * - Judgment standards
 * - Output templates
 *
 * The agent loads skills dynamically and follows the skill's guidance.
 */
public class SkillRegistry {

    private static final Logger logger = LoggerFactory.getLogger(SkillRegistry.class);

    private final Path skillsDir;
    private final Map<String, Skill> skills;
    private final Set<String> activeSkillNames;

    public SkillRegistry(Path skillsDir) {
        this.skillsDir = skillsDir;
        this.skills = new HashMap<>();
        this.activeSkillNames = ConcurrentHashMap.newKeySet();
        loadAllSkills();
    }

    public SkillRegistry() {
        this(Path.of(System.getProperty("user.home"), ".harness", "skills"));
    }

    /**
     * Load all skills from the skills directory.
     */
    private void loadAllSkills() {
        if (!Files.exists(skillsDir)) {
            try {
                Files.createDirectories(skillsDir);
            } catch (IOException e) {
                logger.warn("Failed to create skills directory: {}", e.getMessage());
            }
            return;
        }

        try (var stream = Files.walk(skillsDir)) {
            stream.filter(Files::isRegularFile)
                .filter(p -> p.toString().endsWith(".md"))
                .forEach(this::loadSkill);
        } catch (IOException e) {
            logger.warn("Failed to list skills: {}", e.getMessage());
        }
    }

    /**
     * Load a single skill file.
     */
    private void loadSkill(Path skillFile) {
        try {
            Skill skill = Skill.fromFile(skillFile);
            skills.put(skill.name(), skill);
            logger.debug("Loaded skill: {}", skill.name());
        } catch (IOException e) {
            logger.warn("Failed to load skill {}: {}", skillFile, e.getMessage());
        }
    }


    /**
     * Get a skill by name.
     */
    public Optional<Skill> getSkill(String name) {
        return Optional.ofNullable(skills.get(name));
    }

    /**
     * List all skill names.
     */
    public List<String> listSkills() {
        return List.copyOf(skills.keySet());
    }

    /**
     * Get all skills.
     */
    public List<Skill> getAllSkills() {
        return List.copyOf(skills.values());
    }

    /**
     * Get all skill metadata (Level 1 - metadata only, no content).
     *
     * This is useful for listing discovered skills without loading full content.
     *
     * @return List of skill metadata
     */
    public List<SkillMetadata> getAllSkillMetadata() {
        return skills.values().stream()
            .map(Skill::metadata)
            .toList();
    }

    /**
     * Get skill metadata by name.
     *
     * @param name Skill name
     * @return SkillMetadata or null if not found
     */
    public SkillMetadata getSkillMetadata(String name) {
        Skill skill = skills.get(name);
        return skill != null ? skill.metadata() : null;
    }

    /**
     * Reload all skills from disk.
     */
    public void reload() {
        skills.clear();
        activeSkillNames.clear();
        loadAllSkills();
    }

    /**
     * Register a skill programmatically.
     *
     * Registration does not activate the skill; callers activate explicitly
     * (matching the Python SDK).
     */
    public void registerSkill(Skill skill) {
        Skill existing = skills.get(skill.name());
        if (existing == null || compareVersions(skill.version(), existing.version()) > 0) {
            skills.put(skill.name(), skill);
        }
    }

    /**
     * Unregister a skill.
     *
     * @param skillName Skill name to remove
     * @return True if removed, false if not found
     */
    public boolean unregister(String skillName) {
        if (skills.remove(skillName) == null) {
            return false;
        }
        activeSkillNames.remove(skillName);
        return true;
    }

    private int compareVersions(String v1, String v2) {
        try {
            String[] a = v1.split("\\.");
            String[] b = v2.split("\\.");
            int n = Math.min(a.length, b.length);
            for (int i = 0; i < n; i++) {
                int cmp = Integer.compare(Integer.parseInt(a[i]), Integer.parseInt(b[i]));
                if (cmp != 0) {
                    return cmp;
                }
            }
            return Integer.compare(a.length, b.length);
        } catch (NumberFormatException e) {
            return v1.compareTo(v2);
        }
    }

    /**
     * Find skills that match the user input.
     *
     * @param userInput User's input text
     * @return List of matching skills
     */
    public List<Skill> findMatchingSkills(String userInput) {
        if (userInput == null || userInput.isEmpty()) {
            return List.of();
        }

        String lowerInput = userInput.toLowerCase();
        List<Skill> matching = new ArrayList<>();

        for (Skill skill : skills.values()) {
            SkillMetadata meta = skill.metadata();
            if (meta == null) continue;

            boolean matched = false;

            // Keyword triggers (substring, case-insensitive)
            List<String> triggers = meta.triggers();
            if (triggers != null) {
                for (String trigger : triggers) {
                    if (trigger != null && !trigger.isEmpty()
                            && lowerInput.contains(trigger.toLowerCase())) {
                        matched = true;
                        break;
                    }
                }
            }

            // Regex pattern triggers
            if (!matched && meta.patterns() != null) {
                for (String pattern : meta.patterns()) {
                    if (pattern == null || pattern.isEmpty()) {
                        continue;
                    }
                    try {
                        if (Pattern.compile(pattern, Pattern.CASE_INSENSITIVE)
                                .matcher(userInput).find()) {
                            matched = true;
                            break;
                        }
                    } catch (PatternSyntaxException e) {
                        logger.warn("Invalid trigger pattern for skill {}: {}",
                            skill.name(), pattern);
                    }
                }
            }

            if (matched) {
                matching.add(skill);
            }
        }

        return matching;
    }

    /**
     * Get all active skills.
     *
     * @return List of skills that have been activated
     */
    public List<Skill> getActiveSkills() {
        List<Skill> active = new ArrayList<>();
        for (String name : activeSkillNames) {
            Skill skill = skills.get(name);
            if (skill != null) {
                active.add(skill);
            }
        }
        return active;
    }

    /**
     * Activate a skill.
     *
     * @param skillName Name of skill to activate
     * @return True if activated, False if not found
     */
    public boolean activate(String skillName) {
        if (skills.containsKey(skillName)) {
            activeSkillNames.add(skillName);
            logger.debug("Activated skill: {}", skillName);
            return true;
        }
        return false;
    }

    /**
     * Deactivate a skill.
     *
     * @param skillName Name of skill to deactivate
     * @return True if deactivated, False if not active
     */
    public boolean deactivate(String skillName) {
        boolean removed = activeSkillNames.remove(skillName);
        if (removed) {
            logger.debug("Deactivated skill: {}", skillName);
        }
        return removed;
    }

    /**
     * Clear all active skills.
     */
    public void clearActive() {
        activeSkillNames.clear();
        logger.debug("Cleared all active skills");
    }

    /**
     * Check a tool against an explicit skill set (intersection semantics).
     *
     * <p>A skill with no declared tools imposes no restriction. Empty input
     * means no narrowing (all tools allowed).</p>
     */
    public boolean isToolAllowedBy(List<Skill> skills, String toolName) {
        if (skills == null || skills.isEmpty()) {
            return true;
        }
        for (Skill skill : skills) {
            SkillMetadata meta = skill.metadata();
            if (meta == null) continue;

            List<String> restricted = meta.restricted();
            if (restricted != null && restricted.contains(toolName)) {
                return false;
            }

            List<String> tools = meta.tools();
            if (tools == null || tools.isEmpty()) {
                String defaultPermission = meta.defaultPermission();
                if (defaultPermission != null && !"allow".equalsIgnoreCase(defaultPermission)) {
                    return false;
                }
                continue; // unrestricted
            }
            if (!tools.contains(toolName)) {
                return false;
            }
        }
        return true;
    }

    /**
     * Check if a tool is allowed by all active skills.
     *
     * @param toolName Name of the tool
     * @return True if the tool is allowed
     */
    public boolean isToolAllowed(String toolName) {
        List<Skill> activeSkills = getActiveSkills();
        if (activeSkills.isEmpty()) {
            return true;
        }
        return isToolAllowedBy(activeSkills, toolName);
    }
}