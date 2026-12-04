package com.harness.governance;

import java.util.List;

/**
 * Governance workflow: an ordered step chain plus shared tools.
 */
public record WorkflowSpec(List<StepSpec> steps, List<String> sharedTools) {

    public StepSpec stepById(String stepId) {
        for (StepSpec step : steps) {
            if (step.id().equals(stepId)) {
                return step;
            }
        }
        return null;
    }
}
