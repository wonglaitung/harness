package com.harness.skills;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

/**
 * A skill definition.
 *
 * Skills are markdown files that define domain-specific knowledge
 * for the agent to follow.
 */
public record Skill(
    String name,
    SkillMetadata metadata,
    String content,
    Path filePath,
    Map<String, Object> governance
) {

    private static final Logger logger = LoggerFactory.getLogger(Skill.class);

    public Skill(String name, SkillMetadata metadata, String content, Path filePath) {
        this(name, metadata, content, filePath, null);
    }

    /**
     * Get skill description.
     */
    public String description() {
        return metadata.description();
    }

    /**
     * Get skill version.
     */
    public String version() {
        return metadata.version();
    }

    /**
     * Get skill enabled status.
     */
    public boolean enabled() {
        return metadata.enabled();
    }

    /**
     * Create a skill without file path.
     */
    public static Skill of(String name, String description, String content) {
        return new Skill(name, new SkillMetadata(description, "1.0", List.of(), List.of(), List.of(), true), content, null);
    }

    /**
     * Create a skill with enabled status.
     */
    public static Skill of(String name, String description, String content, boolean enabled) {
        return new Skill(name, new SkillMetadata(description, "1.0", List.of(), List.of(), List.of(), enabled), content, null);
    }

    /**
     * Load a skill from a markdown file.
     *
     * @param path Path to the skill markdown file
     * @return Loaded skill
     * @throws IOException if file cannot be read
     */
    public static Skill fromFile(Path path) throws IOException {
        String content = Files.readString(path);
        String fileName = path.getFileName().toString();

        // Frontmatter name wins; fall back to filename (matching Python).
        String name = parseName(content);
        if (name.isEmpty()) {
            name = fileName.endsWith(".md")
                ? fileName.substring(0, fileName.length() - 3)
                : fileName;
        }

        // Parse metadata from frontmatter
        SkillMetadata metadata = parseMetadata(content, name);
        String body = extractBody(content);
        Map<String, Object> governance = parseGovernance(content);

        return new Skill(name, metadata, body, path, governance);
    }

    private static String parseName(String content) {
        if (!content.startsWith("---")) {
            return "";
        }
        int endIdx = content.indexOf("\n---", 3);
        if (endIdx < 0) {
            endIdx = content.indexOf("---", 3);
        }
        if (endIdx < 0) {
            return "";
        }
        for (String rawLine : content.substring(3, endIdx).split("\n")) {
            String line = rawLine.trim();
            if (line.startsWith("name:")) {
                return unquote(line.substring("name:".length()).trim());
            }
        }
        return "";
    }

    @SuppressWarnings("unchecked")
    private static Map<String, Object> parseGovernance(String content) {
        if (!content.startsWith("---")) {
            return null;
        }
        int endIdx = content.indexOf("\n---", 3);
        if (endIdx < 0) {
            endIdx = content.indexOf("---", 3);
        }
        if (endIdx < 0) {
            return null;
        }
        try {
            Object loaded = new org.yaml.snakeyaml.Yaml()
                .load(content.substring(3, endIdx));
            if (loaded instanceof Map<?, ?> map) {
                Object governance = map.get("governance");
                if (governance instanceof Map<?, ?>) {
                    return (Map<String, Object>) governance;
                }
            }
        } catch (RuntimeException e) {
            logger.warn("Failed to parse skill governance block: {}", e.getMessage());
        }
        return null;
    }

    /**
     * Parse skill metadata from frontmatter.
     */
    private static SkillMetadata parseMetadata(String content, String skillName) {
        String description = "";
        String version = "1.0";
        boolean enabled = true;
        List<String> tools = new ArrayList<>();
        List<String> restricted = new ArrayList<>();
        List<String> triggers = new ArrayList<>();
        List<String> patterns = new ArrayList<>();
        String defaultPermission = "allow";
        boolean toolsDeclared = false;
        boolean triggersDeclared = false;

        if (content.startsWith("---")) {
            int endIdx = content.indexOf("\n---", 3);
            if (endIdx < 0) {
                endIdx = content.indexOf("---", 3);
            }
            if (endIdx > 0) {
                String frontmatter = content.substring(3, endIdx).trim();
                String section = null;
                String subsection = null;

                for (String rawLine : frontmatter.split("\n")) {
                    String line = rawLine.stripTrailing();
                    if (line.isBlank()) {
                        continue;
                    }
                    String trimmed = line.trim();
                    if (trimmed.startsWith("#")) {
                        continue;
                    }

                    int indent = line.length() - line.stripLeading().length();
                    if (indent == 0) {
                        section = null;
                        subsection = null;
                        if (trimmed.startsWith("description:")) {
                            description = unquote(trimmed.substring("description:".length()).trim());
                        } else if (trimmed.startsWith("version:")) {
                            version = unquote(trimmed.substring("version:".length()).trim());
                        } else if (trimmed.startsWith("enabled:")) {
                            String value = unquote(trimmed.substring("enabled:".length()).trim()).toLowerCase();
                            enabled = !value.equals("false") && !value.equals("no") && !value.equals("0");
                        } else if (trimmed.equals("tools:")) {
                            section = "tools";
                            toolsDeclared = true;
                        } else if (trimmed.equals("triggers:")) {
                            section = "triggers";
                            triggersDeclared = true;
                        }
                        continue;
                    }

                    if ("tools".equals(section)) {
                        if (trimmed.startsWith("allowed:")) {
                            subsection = "allowed";
                            tools.addAll(parseInlineList(trimmed.substring("allowed:".length())));
                        } else if (trimmed.startsWith("restricted:")) {
                            subsection = "restricted";
                            restricted.addAll(parseInlineList(trimmed.substring("restricted:".length())));
                        } else if (trimmed.startsWith("default_permission:")) {
                            defaultPermission = unquote(
                                trimmed.substring("default_permission:".length()).trim()).toLowerCase();
                        } else if (trimmed.endsWith(":")) {
                            subsection = trimmed.substring(0, trimmed.length() - 1);
                        } else if (trimmed.startsWith("- ")) {
                            String item = unquote(trimmed.substring(2).trim());
                            if (subsection == null || "allowed".equals(subsection)) {
                                tools.add(item);
                            } else if ("restricted".equals(subsection)) {
                                restricted.add(item);
                            }
                        }
                    } else if ("triggers".equals(section)) {
                        if (trimmed.startsWith("keywords:")) {
                            subsection = "keywords";
                            triggers.addAll(parseInlineList(trimmed.substring("keywords:".length())));
                        } else if (trimmed.startsWith("patterns:")) {
                            subsection = "patterns";
                            patterns.addAll(parseInlineList(trimmed.substring("patterns:".length())));
                        } else if (trimmed.endsWith(":")) {
                            subsection = trimmed.substring(0, trimmed.length() - 1);
                        } else if (trimmed.startsWith("- ")) {
                            String item = unquote(trimmed.substring(2).trim());
                            if (subsection == null || "keywords".equals(subsection)) {
                                triggers.add(item);
                            } else if ("patterns".equals(subsection)) {
                                patterns.add(item);
                            }
                        }
                    }
                }
            }
        }

        if (description.isEmpty()) {
            description = extractDescription(content, skillName);
        }
        if (!toolsDeclared) {
            tools = new ArrayList<>(extractTools(content));
        }

        return new SkillMetadata(description, version, List.of(), tools, restricted, triggers, patterns, defaultPermission, enabled);
    }

    private static List<String> parseInlineList(String raw) {
        String value = raw.trim();
        if (value.startsWith("[") && value.endsWith("]")) {
            value = value.substring(1, value.length() - 1);
        }
        if (value.isBlank()) {
            return List.of();
        }
        List<String> items = new ArrayList<>();
        for (String part : value.split(",")) {
            String item = unquote(part.trim());
            if (!item.isEmpty()) {
                items.add(item);
            }
        }
        return items;
    }

    private static String unquote(String value) {
        if (value.length() >= 2
                && ((value.startsWith("\"") && value.endsWith("\""))
                    || (value.startsWith("'") && value.endsWith("'")))) {
            return value.substring(1, value.length() - 1);
        }
        return value;
    }

    /**
     * Extract body content after frontmatter.
     */
    private static String extractBody(String content) {
        if (!content.startsWith("---")) {
            return content;
        }

        int endIdx = content.indexOf("---", 3);
        if (endIdx == -1) {
            return content;
        }

        return content.substring(endIdx + 3).trim();
    }

    /**
     * Extract description from skill content.
     */
    private static String extractDescription(String content, String skillName) {
        // Look for first paragraph after title
        String[] lines = content.split("\n");
        for (int i = 0; i < lines.length; i++) {
            String line = lines[i].trim();
            if (line.startsWith("# ") && i + 1 < lines.length) {
                // Find next non-empty, non-header line
                for (int j = i + 1; j < lines.length; j++) {
                    String nextLine = lines[j].trim();
                    if (!nextLine.isEmpty() && !nextLine.startsWith("#")) {
                        return nextLine.length() > 200
                            ? nextLine.substring(0, 200) + "..."
                            : nextLine;
                    }
                }
            }
        }
        return "Skill: " + skillName;
    }

    /**
     * Extract tool requirements from skill content.
     */
    private static List<String> extractTools(String content) {
        // Simple extraction - look for "Tools:" or "工具:" section
        List<String> tools = List.of();
        String[] lines = content.split("\n");
        for (int i = 0; i < lines.length; i++) {
            String line = lines[i].trim();
            if (line.startsWith("Tools:") || line.startsWith("工具:") || line.startsWith("## Tools")) {
                // Collect tools from following lines
                List<String> foundTools = new ArrayList<>();
                for (int j = i + 1; j < lines.length && j < i + 20; j++) {
                    String toolLine = lines[j].trim();
                    if (toolLine.isEmpty() || toolLine.startsWith("#")) break;
                    if (toolLine.startsWith("- ") || toolLine.startsWith("* ")) {
                        foundTools.add(toolLine.substring(2));
                    }
                }
                if (!foundTools.isEmpty()) {
                    return foundTools;
                }
            }
        }
        return tools;
    }
}