package com.harness.skills;

import static org.junit.jupiter.api.Assertions.*;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

class SkillInjectorTest {

    @TempDir
    Path tempDir;

    private SkillRegistry registry;

    @BeforeEach
    void setUp() {
        registry = new SkillRegistry(tempDir);
    }

    private Skill skill(String name, List<String> tools, List<String> triggers) {
        SkillMetadata meta = new SkillMetadata(
            name, "1.0", List.of(), tools, triggers, true);
        return new Skill(name, meta, "body", null);
    }

    @Test
    void testSelectSkillsMergesActiveAndMatched() {
        SkillInjector injector = new SkillInjector(registry);
        registry.registerSkill(skill("active", List.of("read"), List.of()));
        registry.registerSkill(skill("matched", List.of("write"), List.of("deploy")));
        registry.activate("active");

        List<String> selected = injector.selectSkills("please deploy")
            .stream().map(Skill::name).toList();

        assertEquals(List.of("matched", "active"), selected);
    }

    @Test
    void testSelectSkillsRespectsCap() {
        InjectionConfig config = InjectionConfig.builder().maxSkillsPerPrompt(1).build();
        SkillInjector injector = new SkillInjector(registry, config);
        registry.registerSkill(skill("a", List.of("read"), List.of("x")));
        registry.registerSkill(skill("b", List.of("write"), List.of("x")));

        assertEquals(1, injector.selectSkills("x").size());
    }

    @Test
    void testToolFilterNoSkillsAllowsAll() {
        SkillInjector injector = new SkillInjector(registry);

        assertTrue(injector.getToolFilter("hello").test("anything"));
    }

    @Test
    void testToolFilterUsesSelectedSkillsIntersection() {
        SkillInjector injector = new SkillInjector(registry);
        registry.registerSkill(skill("reader", List.of("read", "write"), List.of()));
        registry.registerSkill(skill("readonly", List.of("read"), List.of()));
        registry.activate("reader");
        registry.activate("readonly");

        var filter = injector.getToolFilter("hello");

        assertTrue(filter.test("read"));
        assertFalse(filter.test("write"));
    }

    @Test
    void testFrontmatterToolsDriveFilter() throws Exception {
        Path file = tempDir.resolve("review.md");
        Files.writeString(file, """
            ---
            name: review
            description: Review code
            tools:
              allowed:
                - read
                - grep
                - write
              restricted: [write]
            triggers:
              keywords: [review, audit]
            ---
            body
            """);

        Skill skill = Skill.fromFile(file);

        assertEquals(List.of("read", "grep", "write"), skill.metadata().tools());
        assertEquals(List.of("write"), skill.metadata().restricted());
        assertTrue(skill.metadata().triggers().contains("review"));

        SkillInjector injector = new SkillInjector(registry);
        registry.registerSkill(skill);
        registry.activate("review");

        var filter = injector.getToolFilter("hello");

        assertTrue(filter.test("read"));
        assertFalse(filter.test("write"));
    }

    @Test
    void testFrontmatterPatternsSelectSkill() throws Exception {
        Path file = tempDir.resolve("deployer.md");
        Files.writeString(file, """
            ---
            name: deployer
            description: Deploy
            tools:
              allowed: [deploy]
            triggers:
              patterns: ["deploy\\s+prod"]
            ---
            body
            """);

        Skill skill = Skill.fromFile(file);
        registry.registerSkill(skill);
        SkillInjector injector = new SkillInjector(registry);

        assertTrue(skill.metadata().patterns().contains("deploy\\s+prod"));

        var matched = injector.getToolFilter("please deploy   prod now");
        assertTrue(matched.test("deploy"));
        assertFalse(matched.test("write"));

        assertTrue(injector.getToolFilter("nothing to see").test("write"));
    }

    @Test
    void testFrontmatterNameWinsOverFilename() throws Exception {
        Path file = tempDir.resolve("file-name.md");
        Files.writeString(file, """
            ---
            name: frontmatter-name
            description: Named skill
            tools:
              allowed: [read]
            ---
            body
            """);

        Skill skill = Skill.fromFile(file);

        assertEquals("frontmatter-name", skill.name());
    }

    @Test
    void testDefaultPermissionDenyWithoutAllowed() throws Exception {
        Path file = tempDir.resolve("deny-all.md");
        Files.writeString(file, """
            ---
            name: deny-all
            description: Deny all tools by default
            tools:
              default_permission: deny
            ---
            body
            """);

        Skill skill = Skill.fromFile(file);

        assertEquals("deny", skill.metadata().defaultPermission());
        assertFalse(registry.isToolAllowedBy(List.of(skill), "read"));
    }

    @Test
    void testAllowedOverridesDefaultPermission() throws Exception {
        Path file = tempDir.resolve("guarded-tools.md");
        Files.writeString(file, """
            ---
            name: guarded-tools
            description: Explicit allow list
            tools:
              allowed: [read]
              default_permission: deny
            ---
            body
            """);

        Skill skill = Skill.fromFile(file);

        assertTrue(registry.isToolAllowedBy(List.of(skill), "read"));
        assertFalse(registry.isToolAllowedBy(List.of(skill), "write"));
    }

    @Test
    void testGovernanceBlockIsPreserved() throws Exception {
        Path file = tempDir.resolve("governed.md");
        Files.writeString(file, """
            ---
            name: governed
            description: Governed skill
            tools:
              allowed: [read]
            governance:
              agent_id: governed
              version: 1.0.0
              tools:
                - name: read
                  capability: read
                  idempotent: true
            ---
            body
            """);

        Skill skill = Skill.fromFile(file);

        assertNotNull(skill.governance());
        assertEquals("governed", skill.governance().get("agent_id"));
        assertEquals("1.0.0", skill.governance().get("version"));
    }

    @Test
    void testGovernanceMissingIsNull() throws Exception {
        Path file = tempDir.resolve("plain.md");
        Files.writeString(file, """
            ---
            name: plain
            description: No governance
            ---
            body
            """);

        assertNull(Skill.fromFile(file).governance());
    }
}
