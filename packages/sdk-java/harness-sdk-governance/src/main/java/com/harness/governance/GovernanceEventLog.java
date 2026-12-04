package com.harness.governance;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.time.Instant;
import java.time.LocalDate;
import java.time.format.DateTimeFormatter;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

import com.fasterxml.jackson.databind.ObjectMapper;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

/**
 * Append-only JSONL event log under {@code <dir>/<yyyyMMdd>/<pid>.jsonl}.
 */
public final class GovernanceEventLog {

    private static final DateTimeFormatter DAY = DateTimeFormatter.BASIC_ISO_DATE;
    private static final Logger logger = LoggerFactory.getLogger(GovernanceEventLog.class);

    private final Path directory;
    private final ObjectMapper mapper = new ObjectMapper();
    private final Object lock = new Object();

    public GovernanceEventLog(Path directory) {
        this.directory = directory;
    }

    /**
     * Delete day directories older than {@code retentionDays}.
     */
    public void cleanup(int retentionDays) {
        if (retentionDays <= 0 || !Files.isDirectory(directory)) {
            return;
        }
        LocalDate cutoff = LocalDate.now().minusDays(retentionDays);
        try (var days = Files.list(directory)) {
            List<Path> dirs = days.filter(Files::isDirectory).toList();
            for (Path day : dirs) {
                LocalDate date;
                try {
                    date = LocalDate.parse(day.getFileName().toString(), DAY);
                } catch (RuntimeException e) {
                    continue;
                }
                if (date.isBefore(cutoff)) {
                    deleteRecursively(day);
                }
            }
        } catch (IOException e) {
            logger.warn("Failed to clean governance event log: {}", e.getMessage());
        }
    }

    private void deleteRecursively(Path root) {
        try (var paths = Files.walk(root)) {
            paths.sorted((a, b) -> b.compareTo(a)).forEach(path -> {
                try {
                    Files.deleteIfExists(path);
                } catch (IOException e) {
                    logger.warn("Failed to delete {}: {}", path, e.getMessage());
                }
            });
        } catch (IOException e) {
            logger.warn("Failed to delete {}: {}", root, e.getMessage());
        }
    }

    public void log(String event, Map<String, Object> fields) {
        Map<String, Object> data = new LinkedHashMap<>();
        data.put("ts", Instant.now().toString());
        data.put("event", event);
        if (fields != null) {
            data.putAll(fields);
        }

        try {
            String line = mapper.writeValueAsString(data);
            Path dayDir = directory.resolve(LocalDate.now().format(DAY));
            Files.createDirectories(dayDir);
            Path file = dayDir.resolve(ProcessHandle.current().pid() + ".jsonl");
            synchronized (lock) {
                Files.writeString(file, line + System.lineSeparator(),
                    StandardOpenOption.CREATE, StandardOpenOption.APPEND);
            }
        } catch (IOException e) {
            throw new GovernanceError("failed to write governance event: " + e.getMessage());
        }
    }
}
