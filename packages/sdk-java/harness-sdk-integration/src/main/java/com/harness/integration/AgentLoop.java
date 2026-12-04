package com.harness.integration;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.function.Consumer;
import java.util.function.Predicate;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import com.harness.core.CircuitBreaker;
import com.harness.core.CircuitBreakerConfig;
import com.harness.core.HookAction;
import com.harness.core.HookContext;
import com.harness.core.HookPoint;
import com.harness.core.HookResult;
import com.harness.core.LLMClient;
import com.harness.core.LoopConfig;
import com.harness.core.OffloadedOutput;
import com.harness.core.OutputOffloader;
import com.harness.core.StuckDetector;
import com.harness.core.StuckDetectorConfig;
import com.harness.core.StuckDetectionResult;
import com.harness.core.StreamEvent;
import com.harness.core.StepBudgetController;
import com.harness.core.StepBudgetConfig;
import com.harness.core.Tool;
import com.harness.core.ToolContext;
import com.harness.core.TracingManager;
import com.harness.core.TraceContext;
import com.harness.core.TracingConfig;
import com.harness.core.ValidationResult;
import com.harness.governance.Decision;
import com.harness.governance.GovernanceGateway;
import com.harness.governance.RunContext;
import com.harness.memory.BuiltContext;
import com.harness.memory.ContextBuilder;
import com.harness.memory.ContextConfig;
import com.harness.types.LLMResponse;
import com.harness.types.Message;
import com.harness.types.ProgressEvent;
import com.harness.types.ProgressEventType;
import com.harness.types.TokenUsage;
import com.harness.types.ToolCall;
import com.harness.types.ToolResult;

/**
 * Agent loop - the core ReAct-style execution engine.
 *
 * Implements the ReAct pattern:
 * 1. Build context from session
 * 2. Call LLM
 * 3. Execute tools if needed
 * 4. Repeat until done or budget exhausted
 *
 * Features:
 * - Circuit breaker for infinite loop detection
 * - Stuck detection for semantic repetition
 * - Step budget for iteration control
 * - Output offloading for large tool results
 * - Lifecycle hooks for extensibility
 * - Progress events for observability
 *
 * Example:
 * <pre>
 * AgentLoop loop = new AgentLoop(llmClient, tools, config);
 * loop.addHook(new MyHook());
 *
 * CompletableFuture<LoopResult> result = loop.run(session, progress -> {
 *     System.out.println(progress);
 * });
 * </pre>
 */
public class AgentLoop {

    private static final Logger logger = LoggerFactory.getLogger(AgentLoop.class);

    private final LLMClient llmClient;
    private final List<Tool> tools;
    private final LoopConfig config;
    private final HookRegistry hookRegistry;

    // Core components
    private final CircuitBreaker circuitBreaker;
    private final StuckDetector stuckDetector;
    private final StepBudgetController stepBudget;
    private final OutputOffloader outputOffloader;
    private final TracingManager tracingManager;
    private final ContextBuilder contextBuilder;

    /** Model-visible tool filter (exposure only). */
    private volatile Predicate<String> toolFilter = toolName -> true;

    /** Optional governance gate (strict mode). */
    private volatile GovernanceGateway governanceGateway;
    private volatile RunContext governanceContext;

    /**
     * Create AgentLoop with LLM client and tools.
     */
    public AgentLoop(LLMClient llmClient, List<Tool> tools) {
        this(llmClient, tools, LoopConfig.defaults(), new HookRegistry());
    }

    /**
     * Create AgentLoop with configuration.
     */
    public AgentLoop(LLMClient llmClient, List<Tool> tools, LoopConfig config) {
        this(llmClient, tools, config, new HookRegistry());
    }

    /**
     * Create AgentLoop with all components.
     */
    public AgentLoop(LLMClient llmClient, List<Tool> tools, LoopConfig config, HookRegistry hookRegistry) {
        this.llmClient = llmClient;
        this.tools = tools != null ? tools : new ArrayList<>();
        this.config = config;
        this.hookRegistry = hookRegistry != null ? hookRegistry : new HookRegistry();

        // Initialize core components
        this.circuitBreaker = config.enableCircuitBreaker()
            ? new CircuitBreaker(CircuitBreakerConfig.defaults())
            : null;

        this.stuckDetector = new StuckDetector(StuckDetectorConfig.defaults());

        this.stepBudget = new StepBudgetController(StepBudgetConfig.builder()
            .maxIterationsPerTask(config.maxIterations())
            .build());

        this.outputOffloader = new OutputOffloader();

        // Initialize tracing manager
        this.tracingManager = new TracingManager(TracingConfig.defaults());
        if (this.tracingManager.isEnabled()) {
            this.tracingManager.setup();
        }

        // Initialize context builder for compression
        this.contextBuilder = ContextBuilder.class.cast(
            new ContextBuilder(ContextConfig.builder()
                .maxTokens(config.contextWindow())
                .systemPrompt(config.systemPrompt())
                .windowSize(config.sessionWindow())
                .enableCompression(config.enableCompression())
                .build())
        );

        logger.info("AgentLoop initialized with maxIterations={}, tools={}, contextWindow={}",
            config.maxIterations(), this.tools.size(), config.contextWindow());
    }

    /**
     * Set the model-visible tool filter for subsequent runs.
     *
     * <p>This narrows the tool definitions sent to the LLM; it does not gate
     * execution. Callers are expected to set it per prompt.</p>
     */
    public void setToolFilter(Predicate<String> toolFilter) {
        this.toolFilter = toolFilter != null ? toolFilter : toolName -> true;
    }

    /**
     * Install the governance gate for subsequent runs.
     */
    public void setGovernance(GovernanceGateway gateway, RunContext context) {
        this.governanceGateway = gateway;
        this.governanceContext = context;
    }

    /**
     * Override the system prompt for subsequent runs (skill injection).
     */
    public void setSystemPrompt(String systemPrompt) {
        this.contextBuilder.setSystemPrompt(systemPrompt != null ? systemPrompt : "");
    }

    /**
     * Add a lifecycle hook.
     */
    public void addHook(com.harness.core.LifecycleHook hook) {
        hookRegistry.register(hook);
    }

    /**
     * Remove a lifecycle hook.
     */
    public void removeHook(com.harness.core.LifecycleHook hook) {
        hookRegistry.unregister(hook);
    }

    /**
     * Run the agent loop with a session.
     *
     * @param session Current session with messages
     * @param onProgress Progress callback (optional)
     * @return LoopResult
     */
    public CompletableFuture<com.harness.types.LoopResult> run(
        com.harness.types.Session session,
        Consumer<Object> onProgress
    ) {
        return run(session, onProgress, LoopRunOptions.defaults());
    }

    public CompletableFuture<com.harness.types.LoopResult> run(
        com.harness.types.Session session,
        Consumer<Object> onProgress,
        LoopRunOptions options
    ) {
        logger.info("Running agent loop for session: {}", session.id());

        return CompletableFuture.supplyAsync(() -> {
            try {
                return runSync(session, onProgress, null, options);
            } catch (Exception e) {
                logger.error("Agent loop error: {}", e.getMessage(), e);
                return com.harness.types.LoopResult.error(session, 0, e.getMessage());
            }
        });
    }

    /**
     * Run the agent loop with streaming output.
     *
     * <p>Mirrors {@link #run} but emits {@link StreamEvent}s (one per iteration:
     * a {@code text} event with the assistant content, a {@code tool_calls} event
     * when the model requests tools, and a final {@code done} event with token
     * usage) in addition to progress events. The returned future resolves with the
     * {@link com.harness.types.LoopResult}.</p>
     *
     * @param session Current session with messages
     * @param onEvent Stream event callback (optional)
     * @return LoopResult
     */
    public CompletableFuture<com.harness.types.LoopResult> streamRun(
        com.harness.types.Session session,
        Consumer<StreamEvent> onEvent
    ) {
        return streamRun(session, onEvent, LoopRunOptions.defaults());
    }

    public CompletableFuture<com.harness.types.LoopResult> streamRun(
        com.harness.types.Session session,
        Consumer<StreamEvent> onEvent,
        LoopRunOptions options
    ) {
        logger.info("Streaming agent loop for session: {}", session.id());

        return CompletableFuture.supplyAsync(() -> {
            try {
                return runSync(session, null, onEvent, options);
            } catch (Exception e) {
                logger.error("Agent loop streaming error: {}", e.getMessage(), e);
                return com.harness.types.LoopResult.error(session, 0, e.getMessage());
            }
        });
    }

    /**
     * Synchronous execution.
     */
    private com.harness.types.LoopResult runSync(
        com.harness.types.Session session,
        Consumer<Object> onProgress,
        Consumer<StreamEvent> onEvent,
        LoopRunOptions options
    ) {
        // Wrap with tracing if enabled
        if (tracingManager != null && tracingManager.isEnabled()) {
            try {
                return tracingManager.withSpan("agent_loop.run", null, () ->
                    runSyncImpl(session, onProgress, onEvent, options)
                );
            } catch (Exception e) {
                logger.error("Tracing error: {}", e.getMessage());
                return runSyncImpl(session, onProgress, onEvent, options);
            }
        }
        return runSyncImpl(session, onProgress, onEvent, options);
    }

    /**
     * Internal implementation of synchronous execution.
     */
    private com.harness.types.LoopResult runSyncImpl(
        com.harness.types.Session session,
        Consumer<Object> onProgress,
        Consumer<StreamEvent> onEvent,
        LoopRunOptions options
    ) {
        // Add trace attributes
        if (tracingManager != null && tracingManager.isEnabled()) {
            tracingManager.addAttribute("session.id", session.id());
            tracingManager.addAttribute("model", llmClient.modelName());
        }

        // Reset state
        stepBudget.startTask();
        if (circuitBreaker != null) {
            circuitBreaker.reset();
        }
        stuckDetector.clearSession(session.id());

        com.harness.types.Session currentSession = session;
        AtomicInteger iteration = new AtomicInteger(0);
        TokenUsage totalUsage = new TokenUsage();
        AtomicInteger streamEventSeq = new AtomicInteger(0);

        // 1. ON_LOOP_START hook
        executeHooks(HookPoint.ON_LOOP_START, currentSession, iteration.get(), null, null);

        // Emit progress event
        emitProgress(onProgress, ProgressEventType.loopStart(session.id()));

        // Main loop
        while (shouldContinue(iteration.get())) {

            // 2. Check circuit breaker
            if (circuitBreaker != null && circuitBreaker.isOpen()) {
                logger.warn("Circuit breaker is open: {}", circuitBreaker.getReason());
                emitStreamEvent(onEvent, StreamEvent.error(
                    circuitBreaker.getReason(), streamEventSeq.incrementAndGet(), "agent-err-" + currentSession.id()));
                return com.harness.types.LoopResult.stuck(
                    currentSession, iteration.get(), circuitBreaker.getReason()
                );
            }

            // 3. BEFORE_LLM_CALL hook
            HookContext beforeLlmContext = buildHookContext(HookPoint.BEFORE_LLM_CALL, currentSession, iteration.get(), null, null);
            if (hookShouldAbort(HookPoint.BEFORE_LLM_CALL, beforeLlmContext)) {
                emitStreamEvent(onEvent, StreamEvent.error(
                    "Interrupted by hook", streamEventSeq.incrementAndGet(), "agent-err-" + currentSession.id()));
                return com.harness.types.LoopResult.interrupted(currentSession, iteration.get());
            }

            emitProgress(onProgress, ProgressEventType.llmCallStart(iteration.get()));

            // 4. Call LLM with retry
            LLMResponse response;
            try {
                response = callLLMWithRetry(currentSession, options);
            } catch (Exception e) {
                // ON_ERROR hook
                HookContext errorContext = HookContext.builder()
                    .hookPoint(HookPoint.ON_ERROR)
                    .sessionId(session.id())
                    .iteration(iteration.get())
                    .messages(currentSession.messages())
                    .error(e)
                    .build();
                executeHooksWithContext(HookPoint.ON_ERROR, errorContext);

                // Record error for circuit breaker
                if (circuitBreaker != null) {
                    circuitBreaker.recordError(e);
                }

                logger.error("LLM call failed: {}", e.getMessage());
                emitStreamEvent(onEvent, StreamEvent.error(
                    e.getMessage(), streamEventSeq.incrementAndGet(), "agent-err-" + currentSession.id()));
                return com.harness.types.LoopResult.error(currentSession, iteration.get(), e.getMessage());
            }

            // Update token usage
            if (response.usage() != null) {
                totalUsage = new TokenUsage(
                    totalUsage.inputTokens() + response.usage().inputTokens(),
                    totalUsage.outputTokens() + response.usage().outputTokens()
                );
                currentSession = currentSession.withTokenUsage(totalUsage);

                // Record token usage in trace
                if (tracingManager != null && tracingManager.isEnabled()) {
                    tracingManager.addAttribute("tokens.input", totalUsage.inputTokens());
                    tracingManager.addAttribute("tokens.output", totalUsage.outputTokens());
                    tracingManager.addAttribute("tokens.total", totalUsage.totalTokens());
                }
            }

            // 5. AFTER_LLM_CALL hook
            HookContext afterLlmContext = buildHookContext(HookPoint.AFTER_LLM_CALL, currentSession, iteration.get(), response, null);
            executeHooksWithContext(HookPoint.AFTER_LLM_CALL, afterLlmContext);

            emitProgress(onProgress, ProgressEventType.llmCallEnd(iteration.get(), response));

            // 5b. Emit streaming events for this iteration
            if (onEvent != null) {
                int seq = streamEventSeq.incrementAndGet();
                if (response.content() != null && !response.content().isEmpty()) {
                    emitStreamEvent(onEvent, StreamEvent.textChunk(
                        response.content(), seq, "agent-text-" + currentSession.id() + "-" + seq));
                }
                if (response.isToolUse() && response.toolCalls() != null && !response.toolCalls().isEmpty()) {
                    emitStreamEvent(onEvent, StreamEvent.toolCalls(
                        response.toolCalls(), streamEventSeq.incrementAndGet(),
                        "agent-tools-" + currentSession.id() + "-" + seq));
                }
            }

            // 6. Stuck detection
            StuckDetectionResult stuck = stuckDetector.check(
                session.id(), currentSession.messages(), iteration.get()
            );
            if (stuck.isStuck()) {
                logger.warn("Stuck detected: {}", stuck.reason());
                emitStreamEvent(onEvent, StreamEvent.error(
                    "Stuck: " + stuck.reason(), streamEventSeq.incrementAndGet(), "agent-err-" + currentSession.id()));
                return com.harness.types.LoopResult.stuck(
                    currentSession, iteration.get(), "Stuck: " + stuck.reason()
                );
            }

            // 7. Handle response
            if (response.isToolUse()) {
                // Execute tools
                for (ToolCall call : response.toolCalls()) {

                    // BEFORE_TOOL_EXECUTE hook
                    HookContext toolContext = buildHookContext(HookPoint.BEFORE_TOOL_EXECUTE, currentSession, iteration.get(), response, call);
                    if (hookShouldAbort(HookPoint.BEFORE_TOOL_EXECUTE, toolContext)) {
                        emitStreamEvent(onEvent, StreamEvent.error(
                            "Interrupted by hook", streamEventSeq.incrementAndGet(), "agent-err-" + currentSession.id()));
                        return com.harness.types.LoopResult.interrupted(currentSession, iteration.get());
                    }

                    emitProgress(onProgress, ProgressEventType.toolExecuteStart(call.name()));

                    // Record for circuit breaker
                    if (circuitBreaker != null) {
                        circuitBreaker.recordCall(call.name(), call.arguments());
                    }

                    // Check step budget
                    var budgetCheck = stepBudget.checkBeforeToolCall(call.name());
                    if (budgetCheck.shouldStop()) {
                        logger.warn("Step budget exceeded: {}", budgetCheck.message());
                        return com.harness.types.LoopResult.maxIterations(currentSession, iteration.get());
                    }

                    // Execute tool
                    ToolResult result;
                    try {
                        result = executeTool(call, currentSession, options);
                        if (circuitBreaker != null) {
                            circuitBreaker.recordSuccess();
                        }
                    } catch (Exception e) {
                        result = ToolResult.failure(call.id(), e.getMessage(), call.name());
                        if (circuitBreaker != null) {
                            circuitBreaker.recordError(e);
                        }
                    }

                    // Offload large output
                    if (result.content() != null && result.content().length() > 50000) {
                        OffloadedOutput offloaded = outputOffloader.offload(
                            result.content(), call.name(), call.id(), session.id()
                        );
                        result = ToolResult.success(
                            call.id(),
                            "[Output offloaded to: " + offloaded.filePath() + "]",
                            call.name()
                        );
                        logger.info("Tool output offloaded: {} chars -> {}",
                            result.content().length(), offloaded.filePath());
                    }

                    // Record tool call in budget
                    stepBudget.recordToolCall(call.name());

                    // AFTER_TOOL_EXECUTE hook
                    HookContext afterToolContext = HookContext.builder()
                        .hookPoint(HookPoint.AFTER_TOOL_EXECUTE)
                        .sessionId(session.id())
                        .iteration(iteration.get())
                        .messages(currentSession.messages())
                        .llmResponse(response)
                        .toolName(call.name())
                        .toolArgs(call.arguments())
                        .toolResult(result)
                        .build();
                    executeHooksWithContext(HookPoint.AFTER_TOOL_EXECUTE, afterToolContext);

                    emitProgress(onProgress, ProgressEventType.toolExecuteEnd(call.name(), result));

                    // Add result to session (use configured tool result role)
                    String toolResultRole = config.toolResultRole() != null ? config.toolResultRole() : "tool";
                    currentSession = currentSession.addMessage(Message.fromToolResult(result, toolResultRole));
                }

                // Add assistant message
                currentSession = currentSession.addMessage(Message.assistant(response.content()));

            } else {
                // No tool calls - complete
                logger.info("Loop completed at iteration {}", iteration.get());

                // Record completion in trace
                if (tracingManager != null && tracingManager.isEnabled()) {
                    tracingManager.addAttribute("result.status", "completed");
                    tracingManager.addAttribute("result.iterations", iteration.get() + 1);
                }

                emitStreamEvent(onEvent, StreamEvent.done(
                    totalUsage, streamEventSeq.incrementAndGet(), "agent-done-" + currentSession.id()));

                return com.harness.types.LoopResult.completed(
                    currentSession, response.content(), iteration.get(), totalUsage
                );
            }

            // Advance iteration
            iteration.incrementAndGet();
            stepBudget.advanceIteration();
        }

        // 8. ON_LOOP_END hook
        executeHooks(HookPoint.ON_LOOP_END, currentSession, iteration.get(), null, null);

        emitProgress(onProgress, ProgressEventType.loopEnd(session.id(), iteration.get()));

        // Max iterations reached
        logger.warn("Max iterations reached: {}", config.maxIterations());
        emitStreamEvent(onEvent, StreamEvent.done(
            totalUsage, streamEventSeq.incrementAndGet(), "agent-done-" + currentSession.id()));
        return com.harness.types.LoopResult.maxIterations(currentSession, iteration.get());
    }

    /**
     * Check if loop should continue.
     */
    private boolean shouldContinue(int iteration) {
        return iteration < config.maxIterations();
    }

    /**
     * Check if hook at a point wants to abort.
     */
    private boolean hookShouldAbort(HookPoint point, HookContext context) {
        List<HookResult> results = hookRegistry.execute(point, context);
        for (HookResult result : results) {
            if (result != null && result.action() == HookAction.ABORT) {
                Object reason = result.metadata().get("reason");
                logger.info("Hook requested abort: {}", reason);
                return true;
            }
        }
        return false;
    }

    /**
     * Call LLM with retry logic and context compression.
     *
     * Uses ContextBuilder to:
     * - Apply sliding window to messages
     * - Compress context if it exceeds budget
     * - Merge compression summary into system prompt
     *
     * This ensures chat template requirements are met (system message first).
     */
    private LLMResponse callLLMWithRetry(com.harness.types.Session session,
                                         LoopRunOptions options) {
        // Build model-visible tools once: used for both context budget and schema
        Predicate<String> filter = options.toolFilter() != null
            ? options.toolFilter() : toolFilter;
        List<Object> visibleTools = new ArrayList<>();
        List<LLMClient.ToolDefinition> toolDefs = new ArrayList<>();
        for (Tool tool : tools) {
            if (!filter.test(tool.name())) {
                continue;
            }
            visibleTools.add(tool);
            toolDefs.add(LLMClient.ToolDefinition.of(
                tool.name(),
                tool.description(),
                tool.inputSchema()
            ));
        }

        // Build context using ContextBuilder (handles compression)
        BuiltContext context = contextBuilder.build(session, null, visibleTools);

        List<Message> messages = context.messages();
        String systemPrompt = options.systemPrompt() != null
            ? options.systemPrompt() : context.systemPrompt();

        // Log compression info if it occurred
        if (context.compressionNeeded() && context.compressionResult() != null) {
            logger.info("Context compressed: {} -> {} tokens (saved {})",
                context.compressionResult().tokensBefore(),
                context.compressionResult().tokensAfter(),
                context.compressionResult().compressionSaved());
        }


        int retries = 0;
        Exception lastError = null;

        while (retries <= config.retryOnError()) {
            try {
                return llmClient.call(messages, toolDefs, systemPrompt);
            } catch (Exception e) {
                lastError = e;
                retries++;

                if (retries <= config.retryOnError()) {
                    // Exponential backoff
                    long delay = (long) (1000 * Math.pow(2, retries - 1));
                    logger.warn("LLM call failed, retry {} in {}ms: {}", retries, delay, e.getMessage());

                    try {
                        Thread.sleep(delay);
                    } catch (InterruptedException ie) {
                        Thread.currentThread().interrupt();
                        throw new RuntimeException("Interrupted during retry", ie);
                    }
                }
            }
        }

        throw new RuntimeException("LLM call failed after " + retries + " retries", lastError);
    }

    /**
     * Execute a tool.
     */
    private ToolResult executeTool(ToolCall call, com.harness.types.Session session,
                                   LoopRunOptions options) {
        GovernanceGateway gateway = options.governanceGateway() != null
            ? options.governanceGateway() : this.governanceGateway;
        RunContext govContext = options.governanceContext() != null
            ? options.governanceContext() : this.governanceContext;
        if (gateway != null) {
            if (govContext == null) {
                return ToolResult.failure(call.id(),
                    "Governance denied: missing run context", call.name());
            }
            Decision decision = gateway.check(govContext, call.name(), call.arguments());
            if (!decision.allowed()) {
                return ToolResult.failure(call.id(),
                    "Governance denied: " + decision.reason(), call.name());
            }
        }

        // Find tool
        Tool tool = findTool(call.name());
        if (tool == null) {
            return finish(call.name(), options,
                ToolResult.failure(call.id(), "Tool not found: " + call.name(), call.name()));
        }

        // Validate arguments
        ValidationResult validation = tool.validate(call.arguments());
        if (!validation.isValid()) {
            return finish(call.name(), options,
                ToolResult.failure(call.id(),
                    "Validation failed: " + validation.error(), call.name()));
        }

        // Build tool context with memory path
        java.nio.file.Path memoryPath = config.memoryMdPath() != null
            ? java.nio.file.Path.of(config.memoryMdPath())
            : java.nio.file.Path.of(System.getProperty("user.home"), ".harness");

        java.util.Map<String, Object> metadata = new java.util.HashMap<>();
        metadata.put("memory_md_path", memoryPath.toString());

        ToolContext ctx = ToolContext.builder()
            .sessionId(session.id())
            .workingDirectory(config.workingDirectory())
            .iteration(stepBudget.getUsage().iterations())
            .metadata(metadata)
            .build();

        // Execute with timeout (per-tool override wins over loop default)
        long timeoutMs = tool.timeoutMs() > 0 ? tool.timeoutMs() : config.timeoutPerTool();
        ToolResult result;
        try {
            result = tool.execute(call.arguments(), ctx)
                .orTimeout(timeoutMs, java.util.concurrent.TimeUnit.MILLISECONDS)
                .join();
        } catch (java.util.concurrent.CompletionException e) {
            Throwable cause = e.getCause() != null ? e.getCause() : e;
            if (cause instanceof java.util.concurrent.TimeoutException) {
                result = ToolResult.failure(
                    call.id(),
                    "Tool execution timed out after " + timeoutMs + "ms",
                    call.name()
                );
            } else {
                result = ToolResult.failure(call.id(), cause.getMessage(), call.name());
            }
        } catch (Exception e) {
            result = ToolResult.failure(call.id(), e.getMessage(), call.name());
        }
        return finish(call.name(), options, result);
    }

    private ToolResult finish(String toolName, LoopRunOptions options,
                              ToolResult result) {
        GovernanceGateway gateway = options.governanceGateway() != null
            ? options.governanceGateway() : this.governanceGateway;
        RunContext context = options.governanceContext() != null
            ? options.governanceContext() : this.governanceContext;
        if (gateway != null && context != null) {
            gateway.recordResult(context, toolName, result.success(),
                result.metadata(), result.content());
        }
        return result;
    }

    /**
     * Find tool by name.
     */
    private Tool findTool(String name) {
        for (Tool tool : tools) {
            if (tool.name().equals(name)) {
                return tool;
            }
        }
        return null;
    }

    /**
     * Execute hooks at a point with a context.
     */
    private void executeHooksWithContext(HookPoint point, HookContext context) {
        hookRegistry.execute(point, context);
    }

    /**
     * Execute hooks at a point.
     */
    private void executeHooks(
        HookPoint point,
        com.harness.types.Session session,
        int iteration,
        LLMResponse response,
        Exception error
    ) {
        HookContext context = HookContext.builder()
            .hookPoint(point)
            .sessionId(session.id())
            .iteration(iteration)
            .messages(session.messages())
            .llmResponse(response)
            .error(error)
            .build();

        hookRegistry.execute(point, context);
    }

    /**
     * Build hook context.
     */
    private HookContext buildHookContext(
        HookPoint point,
        com.harness.types.Session session,
        int iteration,
        LLMResponse response,
        ToolCall toolCall
    ) {
        return new HookContext(
            point,
            session.id(),
            iteration,
            session.messages(),
            response,
            toolCall
        );
    }

    /**
     * Emit progress event if callback is set.
     */
    private void emitProgress(Consumer<Object> onProgress, ProgressEvent event) {
        if (onProgress != null && config.enableProgress()) {
            try {
                onProgress.accept(event);
            } catch (Exception e) {
                logger.warn("Progress callback error: {}", e.getMessage());
            }
        }
    }

    /**
     * Emit a streaming event if a callback is set.
     */
    private void emitStreamEvent(Consumer<StreamEvent> onEvent, StreamEvent event) {
        if (onEvent != null) {
            try {
                onEvent.accept(event);
            } catch (Exception e) {
                logger.warn("Stream event callback error: {}", e.getMessage());
            }
        }
    }

    /**
     * Get circuit breaker stats.
     */
    public Map<String, Object> getCircuitBreakerStats() {
        return circuitBreaker != null ? circuitBreaker.getStats() : Map.of();
    }

    /**
     * Get step budget stats.
     */
    public Map<String, Object> getBudgetStats() {
        return stepBudget.getUsageReport();
    }

    /**
     * Reset all state.
     */
    public void reset() {
        if (circuitBreaker != null) {
            circuitBreaker.reset();
        }
        stuckDetector.reset();
        stepBudget.startTask(); // Resets counters
        hookRegistry.reset();
    }
}