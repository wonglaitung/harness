package com.harness.governance;

/**
 * One governance decision for a tool call.
 */
public record Decision(boolean allowed, String reason, String rule) {

    public static Decision allow(String reason) {
        return new Decision(true, reason, "allow");
    }

    public static Decision deny(String rule, String reason) {
        return new Decision(false, reason, rule);
    }
}
