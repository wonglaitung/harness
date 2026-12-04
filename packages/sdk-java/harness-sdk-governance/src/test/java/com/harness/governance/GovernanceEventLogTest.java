package com.harness.governance;

import static org.junit.jupiter.api.Assertions.*;

import java.nio.file.Files;
import java.nio.file.Path;
import java.time.LocalDate;
import java.time.format.DateTimeFormatter;
import java.util.Map;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

class GovernanceEventLogTest {

    @TempDir
    Path dir;

    @Test
    void testCleanupRemovesExpiredDaysOnly() throws Exception {
        GovernanceEventLog log = new GovernanceEventLog(dir);
        log.log("test_event", Map.of("x", 1));

        Path old = dir.resolve(LocalDate.now().minusDays(40)
            .format(DateTimeFormatter.BASIC_ISO_DATE));
        Path recent = dir.resolve(LocalDate.now().minusDays(1)
            .format(DateTimeFormatter.BASIC_ISO_DATE));
        Files.createDirectories(old);
        Files.createDirectories(recent);

        log.cleanup(30);

        assertFalse(Files.exists(old));
        assertTrue(Files.exists(recent));
    }
}
