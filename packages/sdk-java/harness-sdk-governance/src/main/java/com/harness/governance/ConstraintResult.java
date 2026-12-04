package com.harness.governance;

import java.util.ArrayList;
import java.util.List;

/**
 * Result of constraint evaluation. {@code ok == false} means deny (fail-closed).
 */
public record ConstraintResult(List<ConstraintViolation> violations, String error) {

    public ConstraintResult {
        violations = violations == null ? List.of() : List.copyOf(violations);
    }

    public static ConstraintResult pass() {
        return new ConstraintResult(List.of(), null);
    }

    public static ConstraintResult failure(String error) {
        return new ConstraintResult(List.of(), error);
    }

    public boolean ok() {
        return violations.isEmpty() && error == null;
    }

    public List<String> messages() {
        if (error != null) {
            return List.of("constraint evaluation failed (fail-closed): " + error);
        }
        List<String> messages = new ArrayList<>();
        for (ConstraintViolation violation : violations) {
            messages.add(violation.fieldName() + ": " + violation.reason());
        }
        return messages;
    }
}
