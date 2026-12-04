package com.harness.governance;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Set;

import com.fasterxml.jackson.databind.ObjectMapper;

/**
 * Evaluator for the GHA-compatible expression subset.
 *
 * <p>Only {@code steps.<id>.outputs|outcome|conclusion} and {@code env.<name>}
 * are readable. Missing paths fail (guard unresolved) rather than defaulting to
 * a truthy value.</p>
 */
public final class ExpressionEvaluator {

    private static final ObjectMapper MAPPER = new ObjectMapper();
    private static final Set<String> ALLOWED_FUNCTIONS = Set.of(
        "contains", "startsWith", "endsWith", "format", "join",
        "toJSON", "fromJSON", "success", "failure", "always", "cancelled"
    );
    private static final Set<String> FORBIDDEN_ROOTS = Set.of(
        "github", "secrets", "matrix", "runner", "needs", "jobs", "inputs", "vars"
    );

    private ExpressionEvaluator() {
    }

    public record StepView(Map<String, String> outputs, String outcome, String conclusion) {
    }

    public record EvalContext(Map<String, Object> env, Map<String, StepView> steps) {
        public EvalContext {
            env = env == null ? Map.of() : env;
            steps = steps == null ? Map.of() : steps;
        }
    }

    public static class ExpressionError extends RuntimeException {
        public ExpressionError(String message) {
            super(message);
        }
    }

    public static boolean evaluateBoolean(String source, EvalContext context) {
        return truthy(evaluate(source, context));
    }

    public static Object evaluate(String source, EvalContext context) {
        String inner = stripWrappers(source);
        if (inner.isEmpty()) {
            throw new ExpressionError("expression is empty");
        }
        Node node = new Parser(tokenize(inner)).parseFull();
        return node.eval(context);
    }

    public static boolean truthy(Object value) {
        if (value == null) {
            return false;
        }
        if (value instanceof Boolean flag) {
            return flag;
        }
        if (value instanceof Number number) {
            return number.doubleValue() != 0;
        }
        if (value instanceof String text) {
            return !text.isEmpty();
        }
        if (value instanceof List<?> list) {
            return !list.isEmpty();
        }
        if (value instanceof Map<?, ?> map) {
            return !map.isEmpty();
        }
        return true;
    }

    private static String stripWrappers(String source) {
        String text = source.trim();
        if (text.startsWith("${{") && text.endsWith("}}")) {
            return text.substring(3, text.length() - 2).trim();
        }
        return text;
    }

    private interface Node {
        Object eval(EvalContext context);
    }

    private record Literal(Object value) implements Node {
        public Object eval(EvalContext context) {
            return value;
        }
    }

    private record ContextRef(List<String> path) implements Node {
        public Object eval(EvalContext context) {
            String root = path.get(0);
            if ("env".equals(root)) {
                if (path.size() != 2) {
                    throw new ExpressionError("env path must be env.<name>");
                }
                return context.env().get(path.get(1));
            }
            if (!"steps".equals(root)) {
                throw new ExpressionError("unsupported context `" + root + "`");
            }
            if (path.size() < 3) {
                throw new ExpressionError("step path needs an attribute");
            }
            StepView step = context.steps().get(path.get(1));
            if (step == null) {
                throw new ExpressionError("step `" + path.get(1) + "` is unresolved");
            }
            String attr = path.get(2);
            return switch (attr) {
                case "outcome" -> step.outcome();
                case "conclusion" -> step.conclusion();
                case "outputs" -> {
                    if (path.size() != 4) {
                        throw new ExpressionError("outputs path needs four segments");
                    }
                    if (!step.outputs().containsKey(path.get(3))) {
                        throw new ExpressionError(
                            "output `" + path.get(3) + "` is unresolved");
                    }
                    yield step.outputs().get(path.get(3));
                }
                default -> throw new ExpressionError("unsupported step attribute `" + attr + "`");
            };
        }
    }

    private record Unary(String op, Node operand) implements Node {
        public Object eval(EvalContext context) {
            return !truthy(operand.eval(context));
        }
    }

    private record Binary(String op, Node left, Node right) implements Node {
        public Object eval(EvalContext context) {
            if ("&&".equals(op)) {
                Object l = left.eval(context);
                return truthy(l) ? right.eval(context) : l;
            }
            if ("||".equals(op)) {
                Object l = left.eval(context);
                return truthy(l) ? l : right.eval(context);
            }
            Object l = left.eval(context);
            Object r = right.eval(context);
            return switch (op) {
                case "==" -> equalsValue(l, r);
                case "!=" -> !equalsValue(l, r);
                case "<" -> compare(l, r) < 0;
                case "<=" -> compare(l, r) <= 0;
                case ">" -> compare(l, r) > 0;
                case ">=" -> compare(l, r) >= 0;
                default -> throw new ExpressionError("unsupported operator `" + op + "`");
            };
        }
    }

    private record Call(String name, List<Node> args) implements Node {
        public Object eval(EvalContext context) {
            List<Object> values = new ArrayList<>();
            for (Node arg : args) {
                values.add(arg.eval(context));
            }
            return switch (name) {
                case "contains" -> contains(values);
                case "startsWith" -> String.valueOf(values.get(0))
                    .startsWith(String.valueOf(values.get(1)));
                case "endsWith" -> String.valueOf(values.get(0))
                    .endsWith(String.valueOf(values.get(1)));
                case "format" -> format(values);
                case "join" -> join(values);
                case "toJSON" -> toJson(values.get(0));
                case "fromJSON" -> fromJson(values.get(0));
                case "__list__" -> values;
                case "success", "always" -> true;
                case "failure", "cancelled" -> false;
                default -> throw new ExpressionError("unsupported function `" + name + "`");
            };
        }
    }

    private static boolean equalsValue(Object left, Object right) {
        if (left instanceof Number a && right instanceof Number b) {
            return a.doubleValue() == b.doubleValue();
        }
        return Objects.equals(left, right);
    }

    private static double compare(Object left, Object right) {
        return Double.compare(asNumber(left), asNumber(right));
    }

    private static double asNumber(Object value) {
        if (value instanceof Boolean) {
            throw new ExpressionError("boolean cannot be compared numerically");
        }
        if (value instanceof Number number) {
            return number.doubleValue();
        }
        if (value instanceof String text) {
            try {
                return Double.parseDouble(text);
            } catch (NumberFormatException e) {
                throw new ExpressionError("cannot convert `" + text + "` to a number");
            }
        }
        throw new ExpressionError("cannot convert value to a number");
    }

    private static Object contains(List<Object> values) {
        Object haystack = values.get(0);
        Object needle = values.get(1);
        if (haystack instanceof List<?> list) {
            return list.contains(needle);
        }
        return String.valueOf(haystack).contains(String.valueOf(needle));
    }

    private static Object format(List<Object> values) {
        String template = String.valueOf(values.get(0));
        for (int i = 1; i < values.size(); i++) {
            template = template.replace("{" + (i - 1) + "}", String.valueOf(values.get(i)));
        }
        return template;
    }

    private static Object join(List<Object> values) {
        Object list = values.get(0);
        String separator = values.size() > 1 ? String.valueOf(values.get(1)) : "";
        if (!(list instanceof List<?> items)) {
            throw new ExpressionError("join expects a list");
        }
        return String.join(separator, items.stream().map(String::valueOf).toList());
    }

    private static Object toJson(Object value) {
        try {
            return MAPPER.writeValueAsString(value);
        } catch (Exception e) {
            throw new ExpressionError("toJSON failed: " + e.getMessage());
        }
    }

    private static Object fromJson(Object value) {
        try {
            return MAPPER.readValue(String.valueOf(value), Object.class);
        } catch (Exception e) {
            throw new ExpressionError("fromJSON failed: " + e.getMessage());
        }
    }

    private record Token(String kind, String value) {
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
                char quote = ch;
                int start = i++;
                StringBuilder value = new StringBuilder().append(quote);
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
                    throw new ExpressionError("unterminated string");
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
                    throw new ExpressionError("invalid number");
                }
                tokens.add(new Token("number", source.substring(start, i)));
                continue;
            }
            if (Character.isLetter(ch) || ch == '_') {
                int start = i++;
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
            throw new ExpressionError("cannot parse `" + ch + "`");
        }
        return tokens;
    }

    private static final class Parser {
        private final List<Token> tokens;
        private int position;

        Parser(List<Token> tokens) {
            this.tokens = tokens;
        }

        Node parseFull() {
            Node node = parseOr();
            if (peek() != null) {
                throw new ExpressionError("unexpected token `" + peek().value() + "`");
            }
            return node;
        }

        private Node parseOr() {
            Node left = parseAnd();
            while (matchOp("||")) {
                left = new Binary("||", left, parseAnd());
            }
            return left;
        }

        private Node parseAnd() {
            Node left = parseEquality();
            while (matchOp("&&")) {
                left = new Binary("&&", left, parseEquality());
            }
            return left;
        }

        private Node parseEquality() {
            Node left = parseComparison();
            while (true) {
                if (matchOp("==")) {
                    left = new Binary("==", left, parseComparison());
                } else if (matchOp("!=")) {
                    left = new Binary("!=", left, parseComparison());
                } else {
                    return left;
                }
            }
        }

        private Node parseComparison() {
            Node left = parseUnary();
            while (true) {
                if (matchOp("<")) {
                    left = new Binary("<", left, parseUnary());
                } else if (matchOp("<=")) {
                    left = new Binary("<=", left, parseUnary());
                } else if (matchOp(">")) {
                    left = new Binary(">", left, parseUnary());
                } else if (matchOp(">=")) {
                    left = new Binary(">=", left, parseUnary());
                } else {
                    return left;
                }
            }
        }

        private Node parseUnary() {
            if (matchOp("!")) {
                return new Unary("!", parseUnary());
            }
            return parsePrimary();
        }

        private Node parsePrimary() {
            Token token = next();
            if (token == null) {
                throw new ExpressionError("unexpected end of expression");
            }
            if ("string".equals(token.kind())) {
                return new Literal(decodeString(token.value()));
            }
            if ("number".equals(token.kind())) {
                return new Literal(Double.parseDouble(token.value()));
            }
            if ("op".equals(token.kind()) && "(".equals(token.value())) {
                Node node = parseOr();
                expect(")");
                return node;
            }
            if ("op".equals(token.kind()) && "[".equals(token.value())) {
                List<Node> items = new ArrayList<>();
                if (!matchOp("]")) {
                    items.add(parseOr());
                    while (matchOp(",")) {
                        items.add(parseOr());
                    }
                    expect("]");
                }
                return new Call("__list__", items);
            }
            if ("ident".equals(token.kind())) {
                String name = token.value();
                if ("true".equals(name)) {
                    return new Literal(true);
                }
                if ("false".equals(name)) {
                    return new Literal(false);
                }
                if ("null".equals(name)) {
                    return new Literal(null);
                }
                if (FORBIDDEN_ROOTS.contains(name)) {
                    throw new ExpressionError("forbidden context `" + name + "`");
                }
                if (matchOp("(")) {
                    List<Node> args = new ArrayList<>();
                    if (!matchOp(")")) {
                        args.add(parseOr());
                        while (matchOp(",")) {
                            args.add(parseOr());
                        }
                        expect(")");
                    }
                    if (!ALLOWED_FUNCTIONS.contains(name)) {
                        throw new ExpressionError("function `" + name + "` is not allowed");
                    }
                    return new Call(name, args);
                }
                List<String> path = new ArrayList<>();
                path.add(name);
                while (matchOp(".")) {
                    Token part = next();
                    if (part == null || !("ident".equals(part.kind())
                            || "number".equals(part.kind()))) {
                        throw new ExpressionError("invalid path segment");
                    }
                    path.add(part.value());
                }
                return new ContextRef(path);
            }
            throw new ExpressionError("cannot parse token `" + token.value() + "`");
        }

        private String decodeString(String raw) {
            char quote = raw.charAt(0);
            String inner = raw.substring(1, raw.length() - 1);
            return quote == '\'' ? inner.replace("''", "'") : inner.replace("\"\"", "\"");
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
                throw new ExpressionError("expected `" + op + "`");
            }
        }
    }
}
