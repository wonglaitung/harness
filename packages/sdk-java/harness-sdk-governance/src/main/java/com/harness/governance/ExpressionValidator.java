package com.harness.governance;

import java.util.ArrayList;
import java.util.List;
import java.util.Set;

/**
 * Validation for the GHA-compatible `if` expression subset (rules 14-18).
 *
 * <p>Validation only: there is no evaluator yet, so conditional steps are not
 * executed in Java. The parser enforces the same restricted grammar and
 * context roots as the Python SDK.</p>
 */
public final class ExpressionValidator {

    public static final Set<String> ALLOWED_FUNCTIONS = Set.of(
        "contains", "startsWith", "endsWith", "format", "join",
        "toJSON", "fromJSON", "success", "failure", "always", "cancelled"
    );
    public static final Set<String> ALLOWED_CONTEXT_ROOTS = Set.of("steps", "env");
    public static final Set<String> FORBIDDEN_CONTEXT_ROOTS = Set.of(
        "github", "secrets", "matrix", "runner", "needs", "jobs", "inputs", "vars"
    );
    public static final Set<String> FORBIDDEN_FUNCTIONS = Set.of("hashFiles");

    private ExpressionValidator() {
    }

    public record Issue(int rule, String message) {
    }

    public static void validate(String condition, String stepId,
                                List<ValidationError> errors) {
        List<Issue> issues = validate(condition);
        for (Issue issue : issues) {
            errors.add(new ValidationError(issue.rule(),
                "workflow.steps." + stepId + ".if", issue.message()));
        }
    }

    public static List<Issue> validate(String condition) {
        List<Issue> issues = new ArrayList<>();
        if (condition == null) {
            return issues;
        }
        String text = condition.trim();
        if (text.startsWith("!") && !isWrapped(text)) {
            issues.add(new Issue(18,
                "`if` starting with `!` must be quoted (YAML tag)"));
        }
        if (!isWrapped(text)) {
            issues.add(new Issue(17,
                "expression must be wrapped in `${{ ... }}`"));
        }

        String inner = stripWrappers(text);
        if (inner.isEmpty()) {
            issues.add(new Issue(14, "expression is empty"));
            return issues;
        }

        try {
            List<Token> tokens = tokenize(inner);
            new Parser(tokens).parse();
        } catch (ExpressionError e) {
            issues.add(new Issue(e.rule(), e.getMessage()));
        }
        return issues;
    }

    public static boolean isWrapped(String source) {
        String text = source.trim();
        return text.startsWith("${{") && text.endsWith("}}");
    }

    private static String stripWrappers(String source) {
        String text = source.trim();
        if (isWrapped(text)) {
            return text.substring(3, text.length() - 2).trim();
        }
        return text;
    }

    private record Token(String kind, String value) {
    }

    private static final class ExpressionError extends RuntimeException {
        private final int rule;

        ExpressionError(int rule, String message) {
            super(message);
            this.rule = rule;
        }

        int rule() {
            return rule;
        }
    }

    private static List<Token> tokenize(String source) {
        List<Token> tokens = new ArrayList<>();
        int i = 0;
        while (i < source.length()) {
            char ch = source.charAt(i);
            if (Character.isWhitespace(ch)) {
                i++;
                continue;
            }
            if (ch == '\'' || ch == '"') {
                int start = i;
                char quote = ch;
                i++;
                StringBuilder value = new StringBuilder();
                value.append(quote);
                boolean closed = false;
                while (i < source.length()) {
                    char current = source.charAt(i);
                    if (current == quote) {
                        if (i + 1 < source.length() && source.charAt(i + 1) == quote) {
                            value.append(quote).append(quote);
                            i += 2;
                            continue;
                        }
                        value.append(quote);
                        i++;
                        closed = true;
                        break;
                    }
                    value.append(current);
                    i++;
                }
                if (!closed) {
                    throw new ExpressionError(14, "unterminated string literal");
                }
                tokens.add(new Token("string", value.toString()));
                continue;
            }
            if (ch == '-' || Character.isDigit(ch)) {
                int start = i;
                if (ch == '-') {
                    i++;
                }
                boolean digits = false;
                while (i < source.length()
                        && (Character.isDigit(source.charAt(i)) || source.charAt(i) == '.')) {
                    if (Character.isDigit(source.charAt(i))) {
                        digits = true;
                    }
                    i++;
                }
                if (!digits) {
                    throw new ExpressionError(14,
                        "invalid character `" + source.charAt(start) + "`");
                }
                tokens.add(new Token("number", source.substring(start, i)));
                continue;
            }
            if (Character.isLetter(ch) || ch == '_') {
                int start = i;
                i++;
                while (i < source.length() && (Character.isLetterOrDigit(source.charAt(i))
                        || source.charAt(i) == '_')) {
                    i++;
                }
                tokens.add(new Token("ident", source.substring(start, i)));
                continue;
            }
            String two = i + 1 < source.length() ? source.substring(i, i + 2) : "";
            if (Set.of("==", "!=", "<=", ">=", "&&", "||").contains(two)) {
                tokens.add(new Token("op", two));
                i += 2;
                continue;
            }
            if ("()[],.!<>+-*/".indexOf(ch) >= 0) {
                tokens.add(new Token("op", String.valueOf(ch)));
                i++;
                continue;
            }
            throw new ExpressionError(14,
                "cannot parse character `" + ch + "`");
        }
        return tokens;
    }

    private static final class Parser {
        private final List<Token> tokens;
        private int position;

        Parser(List<Token> tokens) {
            this.tokens = tokens;
        }

        void parse() {
            if (tokens.isEmpty()) {
                throw new ExpressionError(14, "expression is empty");
            }
            parseOr();
            if (peek() != null) {
                throw new ExpressionError(14,
                    "unexpected token `" + peek().value() + "`");
            }
        }

        private void parseOr() {
            parseAnd();
            while (matchOp("||")) {
                parseAnd();
            }
        }

        private void parseAnd() {
            parseEquality();
            while (matchOp("&&")) {
                parseEquality();
            }
        }

        private void parseEquality() {
            parseComparison();
            while (matchOp("==") || matchOp("!=")) {
                parseComparison();
            }
        }

        private void parseComparison() {
            parseUnary();
            while (matchOp("<") || matchOp("<=") || matchOp(">") || matchOp(">=")) {
                parseUnary();
            }
        }

        private void parseUnary() {
            if (matchOp("!")) {
                parseUnary();
                return;
            }
            parsePrimary();
        }

        private void parsePrimary() {
            Token token = next();
            if (token == null) {
                throw new ExpressionError(14, "unexpected end of expression");
            }
            if ("string".equals(token.kind()) || "number".equals(token.kind())) {
                return;
            }
            if ("op".equals(token.kind()) && "(".equals(token.value())) {
                parseOr();
                expect(")");
                return;
            }
            if ("op".equals(token.kind()) && "[".equals(token.value())) {
                if (matchOp("]")) {
                    return;
                }
                parseOr();
                while (matchOp(",")) {
                    parseOr();
                }
                expect("]");
                return;
            }
            if ("ident".equals(token.kind())) {
                String name = token.value();
                if (name.equals("true") || name.equals("false") || name.equals("null")) {
                    return;
                }
                if (FORBIDDEN_CONTEXT_ROOTS.contains(name)) {
                    throw new ExpressionError(15,
                        "forbidden context `" + name + "`");
                }
                if (FORBIDDEN_FUNCTIONS.contains(name)) {
                    throw new ExpressionError(15,
                        "forbidden function `" + name + "`");
                }
                if (matchOp("(")) {
                    if (!ALLOWED_FUNCTIONS.contains(name)) {
                        throw new ExpressionError(14,
                            "function `" + name + "` is not allowed");
                    }
                    if (!matchOp(")")) {
                        parseOr();
                        while (matchOp(",")) {
                            parseOr();
                        }
                        expect(")");
                    }
                    return;
                }
                if (!ALLOWED_CONTEXT_ROOTS.contains(name)) {
                    throw new ExpressionError(15,
                        "context `" + name + "` is not allowed");
                }
                while (matchOp(".")) {
                    Token part = next();
                    if (part == null || !("ident".equals(part.kind())
                            || "number".equals(part.kind()))) {
                        throw new ExpressionError(14, "invalid path segment");
                    }
                }
                return;
            }
            throw new ExpressionError(14,
                "cannot parse token `" + token.value() + "`");
        }

        private Token peek() {
            return position < tokens.size() ? tokens.get(position) : null;
        }

        private Token next() {
            return position < tokens.size() ? tokens.get(position++) : null;
        }

        private boolean matchOp(String op) {
            Token token = peek();
            if (token != null && "op".equals(token.kind()) && op.equals(token.value())) {
                position++;
                return true;
            }
            return false;
        }

        private void expect(String op) {
            if (!matchOp(op)) {
                throw new ExpressionError(14, "expected `" + op + "`");
            }
        }
    }
}
