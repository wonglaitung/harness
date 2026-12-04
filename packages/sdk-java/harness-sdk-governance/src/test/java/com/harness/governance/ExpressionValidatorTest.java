package com.harness.governance;

import static org.junit.jupiter.api.Assertions.*;

import java.util.List;

import org.junit.jupiter.api.Test;

class ExpressionValidatorTest {

    private boolean hasRule(List<ExpressionValidator.Issue> issues, int rule) {
        return issues.stream().anyMatch(issue -> issue.rule() == rule);
    }

    @Test
    void testValidWrappedExpression() {
        List<ExpressionValidator.Issue> issues = ExpressionValidator.validate(
            "${{ steps.collect.outputs.aml_hit == 'true' }}");

        assertTrue(issues.isEmpty(), issues.toString());
    }

    @Test
    void testAllowedFunction() {
        List<ExpressionValidator.Issue> issues = ExpressionValidator.validate(
            "${{ contains(steps.collect.outputs.hit, 'yes') }}");

        assertTrue(issues.isEmpty(), issues.toString());
    }

    @Test
    void testMustBeWrapped() {
        List<ExpressionValidator.Issue> issues = ExpressionValidator.validate(
            "steps.collect.outputs.hit == 'true'");

        assertTrue(hasRule(issues, 17), issues.toString());
    }

    @Test
    void testForbiddenContexts() {
        assertTrue(hasRule(ExpressionValidator.validate("${{ secrets.TOKEN }}"), 15));
        assertTrue(hasRule(ExpressionValidator.validate("${{ github.sha }}"), 15));
        assertTrue(hasRule(ExpressionValidator.validate("${{ vars.X }}"), 15));
    }

    @Test
    void testForbiddenFunction() {
        assertTrue(hasRule(
            ExpressionValidator.validate("${{ hashFiles('x') }}"), 15));
    }

    @Test
    void testSyntaxError() {
        assertTrue(hasRule(
            ExpressionValidator.validate("${{ steps. }}"), 14));
    }

    @Test
    void testUnknownContextRoot() {
        assertTrue(hasRule(
            ExpressionValidator.validate("${{ foo.bar }}"), 15));
    }

    @Test
    void testBareBangMustBeQuoted() {
        assertTrue(hasRule(
            ExpressionValidator.validate("!steps.collect.outputs.hit"), 18));
    }
}
