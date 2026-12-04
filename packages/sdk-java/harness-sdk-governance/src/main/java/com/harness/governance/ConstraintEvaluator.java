package com.harness.governance;

import java.io.File;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.regex.Pattern;

/**
 * Deterministic business-constraint evaluation.
 *
 * <p>Fail-closed: type errors are evaluation failures, not passes. Violations
 * never include raw values.</p>
 */
public final class ConstraintEvaluator {

    private ConstraintEvaluator() {
    }

    public static ConstraintResult evaluate(Map<String, Object> arguments,
                                            Map<String, Object> constraints) {
        if (constraints == null || constraints.isEmpty()) {
            return ConstraintResult.pass();
        }

        List<ConstraintViolation> violations = new ArrayList<>();

        for (Object name : asList(constraints.get("required_fields"))) {
            if (!arguments.containsKey(String.valueOf(name))) {
                violations.add(new ConstraintViolation(String.valueOf(name),
                    "required field is missing"));
            }
        }

        Object allowedRaw = constraints.get("allowed_values");
        if (allowedRaw instanceof Map<?, ?> allowedMap) {
            for (Map.Entry<?, ?> entry : allowedMap.entrySet()) {
                String name = String.valueOf(entry.getKey());
                if (!arguments.containsKey(name)) {
                    continue;
                }
                List<Object> allowed = asList(entry.getValue());
                if (!allowed.contains(arguments.get(name))) {
                    violations.add(new ConstraintViolation(name,
                        "value is not in the allowed set"));
                }
            }
        }

        Object rangesRaw = constraints.get("numeric_ranges");
        if (rangesRaw instanceof Map<?, ?> rangeMap) {
            for (Map.Entry<?, ?> entry : rangeMap.entrySet()) {
                String name = String.valueOf(entry.getKey());
                if (!arguments.containsKey(name)) {
                    continue;
                }
                List<Object> bounds = asList(entry.getValue());
                if (bounds.size() != 2) {
                    return ConstraintResult.failure(
                        "numeric_ranges." + name + " must be (min, max)");
                }
                Double numeric = asNumber(arguments.get(name));
                if (numeric == null) {
                    return ConstraintResult.failure(
                        "argument `" + name + "` is not numeric");
                }
                Double low = asNumber(bounds.get(0));
                Double high = asNumber(bounds.get(1));
                if (low == null || high == null) {
                    return ConstraintResult.failure(
                        "numeric_ranges." + name + " bounds must be numeric");
                }
                if (numeric < low || numeric > high) {
                    violations.add(new ConstraintViolation(name,
                        "value is outside the allowed range"));
                }
            }
        }

        Object amountField = constraints.get("amount_field");
        if (amountField != null && arguments.containsKey(String.valueOf(amountField))) {
            String name = String.valueOf(amountField);
            Double numeric = asNumber(arguments.get(name));
            if (numeric == null) {
                return ConstraintResult.failure(
                    "amount field `" + name + "` is not numeric");
            }
            Double max = asNumber(constraints.get("max_amount"));
            Double min = asNumber(constraints.get("min_amount"));
            if (max != null && numeric > max) {
                violations.add(new ConstraintViolation(name, "amount exceeds maximum"));
            }
            if (min != null && numeric < min) {
                violations.add(new ConstraintViolation(name, "amount is below minimum"));
            }
        }

        Object maxCalls = constraints.get("max_calls_per_run");
        if (maxCalls != null && !(maxCalls instanceof Integer)) {
            return ConstraintResult.failure("max_calls_per_run must be an integer");
        }

        List<Object> denyPaths = asList(constraints.get("deny_paths"));
        if (!denyPaths.isEmpty()) {
            Object target = arguments.get("path");
            if (target == null) {
                target = arguments.get("file_path");
            }
            if (target != null) {
                for (Object pattern : denyPaths) {
                    if (matchesDeny(String.valueOf(target), String.valueOf(pattern))) {
                        violations.add(new ConstraintViolation("path",
                            "path matches the deny list"));
                        break;
                    }
                }
            }
        }

        return new ConstraintResult(violations, null);
    }

    public static boolean matchesDeny(String target, String pattern) {
        String normalized = normalize(target);
        String expanded = normalize(pattern);
        if (expanded.indexOf('*') >= 0 || expanded.indexOf('?') >= 0
                || expanded.indexOf('[') >= 0) {
            Pattern regex = globToRegex(expanded);
            if (regex.matcher(normalized).matches()) {
                return true;
            }
            String[] parts = normalized.split(Pattern.quote(File.separator));
            StringBuilder prefix = new StringBuilder();
            for (int i = 0; i < parts.length - 1; i++) {
                if (i > 0) {
                    prefix.append(File.separator);
                }
                prefix.append(parts[i]);
                if (i == 0 && normalized.startsWith(File.separator)) {
                    prefix.insert(0, File.separator);
                }
                if (regex.matcher(prefix.toString()).matches()) {
                    return true;
                }
            }
            return false;
        }
        return normalized.equals(expanded)
            || normalized.startsWith(expanded + File.separator);
    }

    private static Pattern globToRegex(String pattern) {
        StringBuilder out = new StringBuilder("^");
        int i = 0;
        while (i < pattern.length()) {
            if (pattern.startsWith("**/", i)) {
                out.append("(?:.*/)?");
                i += 3;
            } else if (pattern.startsWith("**", i)) {
                out.append(".*");
                i += 2;
            } else {
                char ch = pattern.charAt(i);
                if (ch == '*') {
                    out.append("[^/]*");
                } else if (ch == '?') {
                    out.append("[^/]");
                } else {
                    out.append(Pattern.quote(String.valueOf(ch)));
                }
                i++;
            }
        }
        out.append("$");
        return Pattern.compile(out.toString());
    }

    private static String normalize(String value) {
        String expanded = value;
        if (expanded.startsWith("~")) {
            expanded = System.getProperty("user.home") + expanded.substring(1);
        }
        return Path.of(expanded).normalize().toString();
    }

    private static List<Object> asList(Object value) {
        if (value instanceof List<?> list) {
            return new ArrayList<>(list);
        }
        return List.of();
    }

    private static Double asNumber(Object value) {
        if (value instanceof Boolean) {
            return null;
        }
        if (value instanceof Number number) {
            return number.doubleValue();
        }
        if (value instanceof String text) {
            try {
                return Double.parseDouble(text);
            } catch (NumberFormatException e) {
                return null;
            }
        }
        return null;
    }
}
