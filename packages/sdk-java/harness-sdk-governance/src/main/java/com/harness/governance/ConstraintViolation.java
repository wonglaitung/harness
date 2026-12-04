package com.harness.governance;

/**
 * One business-constraint violation (field name only; never the raw value).
 */
public record ConstraintViolation(String fieldName, String reason) {
}
