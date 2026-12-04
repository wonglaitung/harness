package com.harness.governance;

import static org.junit.jupiter.api.Assertions.*;

import java.util.Map;

import org.junit.jupiter.api.Test;

class ExpressionEvaluatorTest {

    private ExpressionEvaluator.EvalContext context() {
        return new ExpressionEvaluator.EvalContext(
            Map.of("MODE", "prod"),
            Map.of("collect",
                new ExpressionEvaluator.StepView(
                    Map.of("hit", "true", "count", "3"),
                    "success", "success")));
    }

    @Test
    void testOutputsAndEnv() {
        assertTrue(ExpressionEvaluator.evaluateBoolean(
            "${{ steps.collect.outputs.hit == 'true' }}", context()));
        assertTrue(ExpressionEvaluator.evaluateBoolean(
            "${{ env.MODE == 'prod' }}", context()));
        assertFalse(ExpressionEvaluator.evaluateBoolean(
            "${{ steps.collect.outputs.hit == 'false' }}", context()));
    }

    @Test
    void testLogicalAndComparison() {
        assertTrue(ExpressionEvaluator.evaluateBoolean(
            "${{ steps.collect.outcome == 'success' && env.MODE == 'prod' }}", context()));
        assertTrue(ExpressionEvaluator.evaluateBoolean(
            "${{ steps.collect.outputs.count >= 3 }}", context()));
    }

    @Test
    void testFunctions() {
        assertTrue(ExpressionEvaluator.evaluateBoolean(
            "${{ contains(steps.collect.outputs.hit, 'ru') }}", context()));
        assertEquals("a-b",
            ExpressionEvaluator.evaluate(
                "${{ format('{0}-{1}', 'a', 'b') }}", context()));
        assertEquals("1|2",
            ExpressionEvaluator.evaluate(
                "${{ join(fromJSON('[1,2]'), '|') }}", context()));
    }

    @Test
    void testUnresolvedOutputFailsClosed() {
        assertThrows(ExpressionEvaluator.ExpressionError.class,
            () -> ExpressionEvaluator.evaluateBoolean(
                "${{ steps.collect.outputs.missing == 'x' }}", context()));
    }
}
