package com.harness.skills;

import java.util.List;

/**
 * Skill metadata from frontmatter.
 */
public record SkillMetadata(
    String description,
    String version,
    List<String> tags,
    List<String> tools,       // Allowed tools for this skill
    List<String> restricted,  // Explicitly denied tools (takes precedence)
    List<String> triggers,    // Keywords that trigger this skill
    List<String> patterns,    // Regex patterns that trigger this skill
    boolean enabled           // Whether this skill is enabled (sync with Python SDK)
) {

    public SkillMetadata(String description, String version, List<String> tags) {
        this(description, version, tags, List.of(), List.of(), List.of(), List.of(), true);
    }

    public SkillMetadata(
            String description,
            String version,
            List<String> tags,
            List<String> tools,
            List<String> triggers,
            boolean enabled) {
        this(description, version, tags, tools, List.of(), triggers, List.of(), enabled);
    }

    public SkillMetadata(
            String description,
            String version,
            List<String> tags,
            List<String> tools,
            List<String> restricted,
            List<String> triggers,
            boolean enabled) {
        this(description, version, tags, tools, restricted, triggers, List.of(), enabled);
    }
}