package com.harness.governance;

/**
 * A fact produced by a tool, usable in step conditions.
 */
public record ToolOutput(String name, String source, String path) {
}
