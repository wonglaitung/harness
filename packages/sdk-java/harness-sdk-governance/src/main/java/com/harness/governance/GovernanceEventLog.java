package com.harness.governance;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.time.Instant;
import java.time.LocalDate;
import java.time.format.DateTimeFormatter;
import java.util.LinkedHashMap;
import java.util.Map;

import com.fasterxml.jackson.databind.ObjectMapper;

/**
 * Append-only JSONL event log under {@code <dir>/<yyyyMMdd>/<pid>.jsonl}.
 */
public final class GovernanceEventLog {

    private static final DateTimeFormatter DAY = DateTimeFormatter.BASIC_ISO_DATE;

    private final Path directory;
    private final ObjectMapper mapper = new ObjectMapper();
    private final Object lock = new Object();

    public GovernanceEventLog(Path directory) {
        this.directory = directory;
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
