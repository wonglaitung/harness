package com.harness.skills;

import static org.junit.jupiter.api.Assertions.*;

import java.nio.file.Path;
import java.util.List;
import java.util.Optional;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

/**
 * Tests for SkillRegistry.
 */
class SkillRegistryTest {

    @TempDir
    Path tempDir;

    private SkillRegistry registry;

    @BeforeEach
    void setUp() {
        // Create registry with empty temp directory
        registry = new SkillRegistry(tempDir);
    }

    @Test
    void testEmptyRegistry() {
        assertTrue(registry.listSkills().isEmpty());
        assertTrue(registry.getAllSkills().isEmpty());
    }

    @Test
    void testRegisterSkill() {
        SkillMetadata metadata = new SkillMetadata("Test skill description", "1.0", List.of());
        Skill skill = new Skill("test", metadata, "Test content", null);

        registry.registerSkill(skill);

        assertEquals(1, registry.listSkills().size());
        assertTrue(registry.listSkills().contains("test"));
    }

    @Test
    void testGetSkill() {
        SkillMetadata metadata = new SkillMetadata("Test skill description", "1.0", List.of());
        Skill skill = new Skill("my-skill", metadata, "Content", null);
        registry.registerSkill(skill);

        Optional<Skill> found = registry.getSkill("my-skill");

        assertTrue(found.isPresent());
        assertEquals("my-skill", found.get().name());
    }

    @Test
    void testGetNonExistentSkill() {
        Optional<Skill> found = registry.getSkill("nonexistent");

        assertFalse(found.isPresent());
    }

    @Test
    void testFindMatchingSkills() {
        // Register skills with triggers
        SkillMetadata codeMeta = new SkillMetadata("Code helper", "1.0",
            List.of(), List.of(), List.of("code", "function", "class"), false);
        Skill codeSkill = new Skill("code-assistant", codeMeta, "Help with code", null);

        SkillMetadata translateMeta = new SkillMetadata("Translator", "1.0",
            List.of(), List.of(), List.of("translate", "翻译"), false);
        Skill translateSkill = new Skill("translator", translateMeta, "Translate text", null);

        registry.registerSkill(codeSkill);
        registry.registerSkill(translateSkill);

        // Test matching
        List<Skill> codeMatches = registry.findMatchingSkills("Help me write code");
        assertTrue(codeMatches.stream().anyMatch(s -> s.name().equals("code-assistant")));

        List<Skill> translateMatches = registry.findMatchingSkills("Please translate this");
        assertTrue(translateMatches.stream().anyMatch(s -> s.name().equals("translator")));

        List<Skill> noMatches = registry.findMatchingSkills("What's the weather?");
        assertTrue(noMatches.isEmpty());
    }

    @Test
    void testFindMatchingSkillsDoesNotUseSkillName() {
        SkillMetadata meta = new SkillMetadata("Test description", "1.0", List.of());
        Skill skill = new Skill("my-custom-skill", meta, "Content", null);
        registry.registerSkill(skill);

        // Python only matches declared triggers, not the skill name itself.
        assertTrue(registry.findMatchingSkills("Use my-custom-skill for this").isEmpty());
    }

    @Test
    void testIsToolAllowedWithNoActiveSkills() {
        // No active skills = all tools allowed
        assertTrue(registry.isToolAllowed("read_file"));
        assertTrue(registry.isToolAllowed("bash"));
        assertTrue(registry.isToolAllowed("any_tool"));
    }

    @Test
    void testGetActiveSkills() {
        // Register active and inactive skills
        SkillMetadata activeMeta = new SkillMetadata("Active", "1.0", List.of(), List.of(), List.of(), true);
        Skill activeSkill = new Skill("active-skill", activeMeta, "Content", null);

        SkillMetadata inactiveMeta = new SkillMetadata("Inactive", "1.0", List.of(), List.of(), List.of(), false);
        Skill inactiveSkill = new Skill("inactive-skill", inactiveMeta, "Content", null);

        registry.registerSkill(activeSkill);
        registry.registerSkill(inactiveSkill);
        registry.activate("active-skill");

        List<Skill> activeSkills = registry.getActiveSkills();
        assertEquals(1, activeSkills.size());
        assertEquals("active-skill", activeSkills.get(0).name());
    }

    @Test
    void testReload() {
        // Register a skill
        Skill skill = new Skill("test", new SkillMetadata("Test description", "1.0", List.of()), "Content", null);
        registry.registerSkill(skill);
        assertEquals(1, registry.listSkills().size());

        registry.activate("test");

        // Reload clears and reloads from disk
        registry.reload();

        // Should be empty since temp dir is empty
        assertTrue(registry.listSkills().isEmpty());
        assertTrue(registry.getActiveSkills().isEmpty());
    }

    @Test
    void testIsToolAllowedByUsesIntersection() {
        Skill a = new Skill("a", new SkillMetadata(
            "a", "1.0", List.of(), List.of("read", "write"), List.of(), true), "", null);
        Skill b = new Skill("b", new SkillMetadata(
            "b", "1.0", List.of(), List.of("read"), List.of(), true), "", null);

        assertTrue(registry.isToolAllowedBy(List.of(a, b), "read"));
        assertFalse(registry.isToolAllowedBy(List.of(a, b), "write"));
        assertTrue(registry.isToolAllowedBy(List.of(), "anything"));
    }

    @Test
    void testRestrictedTakesPrecedenceOverAllowed() {
        Skill skill = new Skill("safe", new SkillMetadata(
            "safe", "1.0", List.of(), List.of("read", "bash"), List.of("bash"),
            List.of(), true), "", null);

        assertTrue(registry.isToolAllowedBy(List.of(skill), "read"));
        assertFalse(registry.isToolAllowedBy(List.of(skill), "bash"));
    }

    @Test
    void testFindMatchingSkillsByRegexPattern() {
        SkillMetadata meta = new SkillMetadata(
            "Regex", "1.0", List.of(),
            List.of(), List.of(), List.of(), List.of("deploy\\s+prod"), true);
        Skill skill = new Skill("deployer", meta, "content", null);
        registry.registerSkill(skill);

        assertEquals(1, registry.findMatchingSkills("deployer deploy   prod").size());
        assertEquals(1, registry.findMatchingSkills("please deploy prod now").size());
        assertTrue(registry.findMatchingSkills("deploy now").isEmpty());
    }

    @Test
    void testRegisterKeepsNewerVersion() {
        Skill v1 = new Skill("same", new SkillMetadata(
            "v1", "1.0", List.of(), List.of("read"), List.of(), true), "", null);
        Skill v2 = new Skill("same", new SkillMetadata(
            "v2", "2.0", List.of(), List.of("write"), List.of(), true), "", null);

        registry.registerSkill(v2);
        registry.registerSkill(v1);

        Skill kept = registry.getSkill("same").orElseThrow();
        assertEquals("2.0", kept.version());
        assertEquals(List.of("write"), kept.metadata().tools());
    }

    @Test
    void testUnregisterRemovesActiveEntry() {
        Skill skill = new Skill("gone", new SkillMetadata("g", "1.0", List.of()), "", null);
        registry.registerSkill(skill);
        registry.activate("gone");

        assertTrue(registry.unregister("gone"));
        assertFalse(registry.getSkill("gone").isPresent());
        assertTrue(registry.getActiveSkills().isEmpty());
        assertFalse(registry.unregister("gone"));
    }

    @Test
    void testConstructorLoadsNestedSkillDirectories() throws Exception {
        Path nested = tempDir.resolve("security");
        java.nio.file.Files.createDirectories(nested);
        java.nio.file.Files.writeString(nested.resolve("audit.md"), """
            ---
            name: audit
            description: Audit skill
            tools:
              allowed: [read]
            ---
            body
            """);

        SkillRegistry nestedRegistry = new SkillRegistry(tempDir);

        assertTrue(nestedRegistry.getSkill("audit").isPresent());
        assertEquals(List.of("read"), nestedRegistry.getSkill("audit").orElseThrow().metadata().tools());
    }

    @Test
    void testSkillAndActiveOrderIsStable() {
        registry.registerSkill(new Skill("a", new SkillMetadata("a", "1.0", List.of()), "", null));
        registry.registerSkill(new Skill("b", new SkillMetadata("b", "1.0", List.of()), "", null));
        registry.registerSkill(new Skill("c", new SkillMetadata("c", "1.0", List.of()), "", null));

        registry.activate("b");
        registry.activate("a");

        assertEquals(List.of("a", "b", "c"), registry.listSkills());
        assertEquals(List.of("b", "a"),
            registry.getActiveSkills().stream().map(Skill::name).toList());
    }
}
