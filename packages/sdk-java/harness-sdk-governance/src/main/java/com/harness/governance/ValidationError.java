package com.harness.governance;

/**
 * One validation error; {@code rule} maps to the design doc's rule number.
 */
public record ValidationError(int rule, String field, String message) {

    @Override
    public String toString() {
        return "rule " + rule + " | " + field + ": " + message;
    }
}
