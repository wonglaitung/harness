package com.harness.governance;

import java.util.List;

/**
 * Result of governance block validation. {@code ok == false} means the block
 * must not be used (strict fail-closed).
 */
public record ValidationResult(List<ValidationError> errors) {

    public boolean ok() {
        return errors.isEmpty();
    }

    public List<String> messages() {
        return errors.stream().map(ValidationError::toString).toList();
    }
}
