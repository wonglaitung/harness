package com.harness.skills;

import static org.junit.jupiter.api.Assertions.*;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

class ProgressiveSkillLoaderTest {

    @TempDir
    Path tempDir;

    private Path writeSkill() throws IOException {
        Path file = tempDir.resolve("guarded.md");
        Files.writeString(file, """
            ---
            name: guarded
            description: Guarded skill
            tools:
              allowed: [read]
            triggers:
              keywords: [audit]
              patterns: ["deploy\\s+prod"]
            ---
            body
            """);
        return file;
    }

    @Test
    void testDiscoverSkillsParsesTriggersAndPatterns() throws IOException {
        writeSkill();
        ProgressiveSkillLoader loader = new ProgressiveSkillLoader();

        List<ProgressiveSkillLoader.SkillMetadata> skills = loader.discoverSkills(tempDir);

        assertEquals(1, skills.size());
        ProgressiveSkillLoader.SkillMetadata meta = skills.get(0);
        assertEquals(List.of("audit"), meta.triggers().get("keywords"));
        assertEquals(List.of("deploy\\s+prod"), meta.triggers().get("patterns"));
    }

    @Test
    void testMatchSkillsUsesKeywordAndPattern() throws IOException {
        writeSkill();
        ProgressiveSkillLoader loader = new ProgressiveSkillLoader();
        List<ProgressiveSkillLoader.SkillMetadata> skills = loader.discoverSkills(tempDir);

        assertEquals(1, loader.matchSkills("please audit this", skills).size());
        assertEquals(1, loader.matchSkills("please deploy   prod now", skills).size());
        assertTrue(loader.matchSkills("nothing to see", skills).isEmpty());
    }

    @Test
    void testLoadFullContentUsesParsedTools() throws IOException {
        writeSkill();
        ProgressiveSkillLoader loader = new ProgressiveSkillLoader();
        ProgressiveSkillLoader.SkillMetadata meta = loader.discoverSkills(tempDir).get(0);

        Skill skill = loader.loadFullContent(meta);

        assertEquals(List.of("read"), skill.metadata().tools());
    }
}
