package com.harness.governance;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Set;

/**
 * Structural and cross-field governance rules.
 *
 * <p>Expression rules (GHA safe subset) are intentionally not checked here;
 * they are a later phase. Rule numbers mirror the Python SDK and design doc.</p>
 */
public final class GovernanceValidator {

    public static final List<String> PLACEHOLDERS =
        List.of("TODO", "TBD", "FIXME", "XXX");
    public static final List<String> FORCE_APPROVAL_CAPABILITIES =
        List.of("payment", "destructive");
    public static final List<String> COMPLETE_MODES = List.of("all", "any");

    private GovernanceValidator() {
    }

    public static ValidationResult validate(GovernanceBlock block) {
        return validate(block, null, null);
    }

    public static ValidationResult validate(GovernanceBlock block,
                                            Set<String> skillAllowedTools,
                                            Set<String> knownToolNames) {
        List<ValidationError> errors = new ArrayList<>();

        // Rule 1: tool must exist in the registry (when known)
        if (knownToolNames != null) {
            for (ToolSpec tool : block.tools()) {
                if (!knownToolNames.contains(tool.name())) {
                    errors.add(new ValidationError(1, "tools." + tool.name(),
                        "tool `" + tool.name() + "` is not registered"));
                }
            }
        }

        validateOutputs(block.tools(), errors);
        validateApproval(block, errors);
        validateMaterial(block, errors);
        validatePlaceholders(block, errors);
        validateWorkflow(block, errors);

        // Rule 29: governance tools subset of skill tools.allowed
        if (skillAllowedTools != null) {
            for (String toolName : block.toolNames()) {
                if (!skillAllowedTools.contains(toolName)) {
                    errors.add(new ValidationError(29, "tools." + toolName,
                        "`" + toolName + "` is not in the skill's tools.allowed"));
                }
            }
        }

        return new ValidationResult(List.copyOf(errors));
    }

    private static void validateOutputs(List<ToolSpec> tools,
                                        List<ValidationError> errors) {
        Set<String> seen = new HashSet<>();
        for (ToolSpec tool : tools) {
            for (ToolOutput output : tool.outputs()) {
                if (!seen.add(output.name())) {
                    errors.add(new ValidationError(3,
                        "tools[" + tool.name() + "].outputs." + output.name(),
                        "output name `" + output.name() + "` is duplicated"));
                }
                if (output.path() == null || output.path().isEmpty()) {
                    errors.add(new ValidationError(3,
                        "tools[" + tool.name() + "].outputs." + output.name() + ".path",
                        "path must not be empty"));
                }
            }
        }
    }

    private static void validateApproval(GovernanceBlock block,
                                         List<ValidationError> errors) {
        Set<String> stepIds = new LinkedHashSet<>();
        for (StepSpec step : block.workflow().steps()) {
            stepIds.add(step.id());
        }

        // Rule 7: approval_required_for references a declared step or tool
        for (String ref : block.approvalRequiredFor()) {
            if (!stepIds.contains(ref) && !block.toolNames().contains(ref)) {
                errors.add(new ValidationError(7, "approval_required_for",
                    "`" + ref + "` is neither a declared step nor a tool"));
            }
        }

        // Rule 20: payment/destructive must be covered by approval
        for (ToolSpec tool : block.tools()) {
            if (!FORCE_APPROVAL_CAPABILITIES.contains(tool.capability())) {
                continue;
            }
            if (!isApprovalCovered(block, tool.name())) {
                errors.add(new ValidationError(20, "tools." + tool.name(),
                    "`" + tool.capability() + "` tool must be covered by approval"));
            }
        }
    }

    private static boolean isApprovalCovered(GovernanceBlock block, String toolName) {
        if (block.approvalRequiredFor().contains(toolName)) {
            return true;
        }
        for (StepSpec step : block.workflow().steps()) {
            if (step.tools().contains(toolName)
                    && block.approvalRequiredFor().contains(step.id())) {
                return true;
            }
        }
        return false;
    }

    private static void validateMaterial(GovernanceBlock block,
                                         List<ValidationError> errors) {
        if (!block.material()) {
            return;
        }
        if (block.workflow().steps().isEmpty()) {
            errors.add(new ValidationError(24, "workflow",
                "material: true requires a workflow with at least one step"));
        }
        boolean hasForced = block.tools().stream()
            .anyMatch(tool -> FORCE_APPROVAL_CAPABILITIES.contains(tool.capability()));
        if (hasForced) {
            boolean covered = block.tools().stream()
                .filter(tool -> FORCE_APPROVAL_CAPABILITIES.contains(tool.capability()))
                .anyMatch(tool -> isApprovalCovered(block, tool.name()));
            if (!covered) {
                errors.add(new ValidationError(25, "approval_required_for",
                    "material: true must cover at least one payment/destructive tool"));
            }
        }
    }

    private static void validatePlaceholders(GovernanceBlock block,
                                             List<ValidationError> errors) {
        checkPlaceholder("approved_by", block.approvedBy(), errors);
        checkPlaceholder("business_intent", block.businessIntent(), errors);
        checkPlaceholder("owners.accountable", block.ownersAccountable(), errors);
        checkPlaceholder("owners.technical", block.ownersTechnical(), errors);
    }

    private static void checkPlaceholder(String field, String value,
                                         List<ValidationError> errors) {
        if (value == null) {
            return;
        }
        String upper = value.trim().toUpperCase();
        if (PLACEHOLDERS.contains(upper) || upper.startsWith("TODO")) {
            errors.add(new ValidationError(26, field,
                "placeholder values are not allowed: " + PLACEHOLDERS));
        }
    }

    private static void validateWorkflow(GovernanceBlock block,
                                         List<ValidationError> errors) {
        WorkflowSpec workflow = block.workflow();
        List<String> stepIds = new ArrayList<>();
        Set<String> whitelist = block.toolNames();

        // Rule 8: step ids unique
        for (StepSpec step : workflow.steps()) {
            if (stepIds.contains(step.id())) {
                errors.add(new ValidationError(8, "workflow.steps." + step.id(),
                    "step id `" + step.id() + "` is duplicated"));
            }
            stepIds.add(step.id());
            if (step.tools().isEmpty()) {
                errors.add(new ValidationError(8,
                    "workflow.steps." + step.id() + ".tools",
                    "step must bind at least one tool"));
            }
        }

        for (int index = 0; index < workflow.steps().size(); index++) {
            StepSpec step = workflow.steps().get(index);

            // Rule 9: a tool cannot be both step-owned and shared
            for (String toolName : step.tools()) {
                if (workflow.sharedTools().contains(toolName)) {
                    errors.add(new ValidationError(9,
                        "workflow.steps." + step.id() + ".tools",
                        "tool `" + toolName + "` is both in a step and shared_tools"));
                }
            }

            // Rule 10: complete must be all/any or a declared tool name
            if (!COMPLETE_MODES.contains(step.complete())
                    && !whitelist.contains(step.complete())) {
                errors.add(new ValidationError(10,
                    "workflow.steps." + step.id() + ".complete",
                    "complete must be " + COMPLETE_MODES + " or a declared tool name"));
            }

            // Rule 12: requires must reference an earlier step
            for (String required : step.requires()) {
                int requiredIndex = stepIds.indexOf(required);
                if (requiredIndex < 0) {
                    errors.add(new ValidationError(12,
                        "workflow.steps." + step.id() + ".requires",
                        "references undeclared step `" + required + "`"));
                } else if (requiredIndex >= index) {
                    errors.add(new ValidationError(12,
                        "workflow.steps." + step.id() + ".requires",
                        "`" + required + "` must be declared before this step"));
                }
            }

            if (step.condition() != null && !step.condition().isBlank()) {
                ExpressionValidator.validate(step.condition(), step.id(), errors);
            }

            // Rule 27: step tools must be in the whitelist
            for (String toolName : step.tools()) {
                if (!whitelist.contains(toolName)) {
                    errors.add(new ValidationError(27,
                        "workflow.steps." + step.id() + ".tools",
                        "tool `" + toolName + "` is not in the governance whitelist"));
                }
            }

            // Rule 21: complete:any must not contain destructive tools
            if ("any".equals(step.complete())) {
                for (String toolName : step.tools()) {
                    ToolSpec spec = block.toolByName(toolName);
                    if (spec != null && "destructive".equals(spec.capability())) {
                        errors.add(new ValidationError(21,
                            "workflow.steps." + step.id(),
                            "complete:any must not contain destructive tool `"
                                + toolName + "`"));
                    }
                }
            }
        }

        // Rule 28: every whitelisted tool must be attributed to a step or shared
        for (String toolName : whitelist) {
            boolean inStep = workflow.steps().stream()
                .anyMatch(step -> step.tools().contains(toolName));
            if (!inStep && !workflow.sharedTools().contains(toolName)) {
                errors.add(new ValidationError(28, "tools." + toolName,
                    "tool is neither in a step nor in shared_tools"));
            }
        }

        // Rule 22: shared tools must be idempotent
        for (String toolName : workflow.sharedTools()) {
            ToolSpec spec = block.toolByName(toolName);
            if (spec != null && !spec.idempotent()) {
                errors.add(new ValidationError(22,
                    "workflow.shared_tools." + toolName,
                    "non-idempotent tool must not be shared"));
            }
        }
    }
}
