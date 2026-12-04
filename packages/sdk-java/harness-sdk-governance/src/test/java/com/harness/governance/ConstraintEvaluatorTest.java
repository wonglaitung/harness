package com.harness.governance;

import static org.junit.jupiter.api.Assertions.*;

import java.util.List;
import java.util.Map;

import org.junit.jupiter.api.Test;

class ConstraintEvaluatorTest {

    @Test
    void testNoConstraintsPasses() {
        assertTrue(ConstraintEvaluator.evaluate(Map.of("x", 1), null).ok());
        assertTrue(ConstraintEvaluator.evaluate(Map.of("x", 1), Map.of()).ok());
    }

    @Test
    void testRequiredField() {
        ConstraintResult result = ConstraintEvaluator.evaluate(
            Map.of(), Map.of("required_fields", List.of("amount")));

        assertFalse(result.ok());
        assertTrue(result.messages().get(0).contains("amount"));
    }

    @Test
    void testAllowedValues() {
        Map<String, Object> constraints = Map.of(
            "allowed_values", Map.of("side", List.of("buy", "sell")));

        assertTrue(ConstraintEvaluator.evaluate(
            Map.of("side", "buy"), constraints).ok());
        assertFalse(ConstraintEvaluator.evaluate(
            Map.of("side", "hold"), constraints).ok());
    }

    @Test
    void testNumericRangeAndFailClosed() {
        Map<String, Object> constraints = Map.of(
            "numeric_ranges", Map.of("amount", List.of(10, 100)));

        assertTrue(ConstraintEvaluator.evaluate(
            Map.of("amount", 50), constraints).ok());
        assertFalse(ConstraintEvaluator.evaluate(
            Map.of("amount", 500), constraints).ok());

        ConstraintResult invalid = ConstraintEvaluator.evaluate(
            Map.of("amount", "abc"), constraints);
        assertFalse(invalid.ok());
        assertNotNull(invalid.error());
    }

    @Test
    void testAmountBounds() {
        Map<String, Object> constraints = Map.of(
            "amount_field", "amount",
            "max_amount", 100,
            "min_amount", 10);

        assertTrue(ConstraintEvaluator.evaluate(
            Map.of("amount", 50), constraints).ok());
        assertFalse(ConstraintEvaluator.evaluate(
            Map.of("amount", 200), constraints).ok());
        assertFalse(ConstraintEvaluator.evaluate(
            Map.of("amount", 1), constraints).ok());
    }

    @Test
    void testDenyPathsPrefixAndGlob() {
        assertTrue(ConstraintEvaluator.matchesDeny("/etc/passwd", "/etc"));
        assertFalse(ConstraintEvaluator.matchesDeny("/etcx/passwd", "/etc"));
        assertTrue(ConstraintEvaluator.matchesDeny(
            "/repo/.git/config", "**/.git/**"));
        assertFalse(ConstraintEvaluator.matchesDeny(
            "/repo/src/Main.java", "**/.git/**"));
    }

    @Test
    void testMaxCallsTypeMustBeInteger() {
        ConstraintResult result = ConstraintEvaluator.evaluate(
            Map.of(), Map.of("max_calls_per_run", "three"));

        assertFalse(result.ok());
        assertNotNull(result.error());
    }
}
