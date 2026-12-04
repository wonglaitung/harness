package com.harness.governance;

import java.util.List;

/**
 * One step in the governance workflow chain.
 */
public record StepSpec(
    String id,
    List<String> tools,
    String complete,
    List<String> requires,
    String condition,
    Integer timeoutMinutes,
    boolean continueOnError
) {
}
