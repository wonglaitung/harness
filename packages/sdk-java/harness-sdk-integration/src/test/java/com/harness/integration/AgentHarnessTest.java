package com.harness.integration;

import static org.junit.jupiter.api.Assertions.*;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;

import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.io.TempDir;
import org.junit.jupiter.api.Test;

import com.harness.core.HarnessConfig;
import com.harness.governance.PolicySnapshot;
import com.harness.skills.Skill;
import com.harness.skills.SkillMetadata;
import com.harness.core.LLMClient;
import com.harness.core.LoopConfig;
import com.harness.core.Tool;
import com.harness.types.LLMResponse;
import com.harness.types.Message;
import com.harness.types.Session;
import com.harness.types.StopReason;
import com.harness.types.TokenUsage;
import com.harness.types.ToolCall;
import com.harness.types.ToolResult;

/**
 * Tests for AgentHarness.
 */
class AgentHarnessTest {

    private MockLLMClient mockLLM;

    @TempDir
    Path governanceDir;

    @BeforeEach
    void setUp() {
        mockLLM = new MockLLMClient();
        System.setProperty("harness.governance.dir", governanceDir.toString());
    }

    @AfterEach
    void tearDown() {
        System.clearProperty("harness.governance.dir");
    }

    @Test
    void testBuilderCreatesHarness() {
        AgentHarness agent = AgentHarness.builder()
            .model("gpt-4o")
            .llmClient(mockLLM)
            .build();

        assertNotNull(agent);
        assertEquals("gpt-4o", agent.getConfig().getModel());
    }

    @Test
    void testRunWithSimpleResponse() {
        mockLLM.setResponse(LLMResponse.builder()
            .content("Hello! How can I help you?")
            .usage(new TokenUsage(10, 20))
            .build());

        AgentHarness agent = AgentHarness.builder()
            .llmClient(mockLLM)
            .build();

        var result = agent.run("Hi").join();

        assertTrue(result.status().toString().equals("COMPLETED"));
        assertNotNull(result.finalResponse());
    }

    @Test
    void testRegisterTool() {
        AgentHarness agent = AgentHarness.builder()
            .llmClient(mockLLM)
            .build();

        Tool tool = new MockTool("test_tool", "A test tool");
        agent.registerTool(tool);

        assertEquals(1, agent.getToolRegistry().size());
    }

    @Test
    void testAddHook() {
        AgentHarness agent = AgentHarness.builder()
            .llmClient(mockLLM)
            .build();

        MockHook hook = new MockHook();
        agent.addHook(hook);

        // Hook should be registered
        assertNotNull(agent.getHookRegistry());
    }

    @Test
    void testGetOrCreateSession() {
        AgentHarness agent = AgentHarness.builder()
            .llmClient(mockLLM)
            .build();

        Session session = agent.getOrCreateSession("test-session");

        assertNotNull(session);
        assertEquals("test-session", session.id());
    }

    @Test
    void testGetStats() {
        AgentHarness agent = AgentHarness.builder()
            .llmClient(mockLLM)
            .build();

        Map<String, Object> stats = agent.getStats();

        assertNotNull(stats);
        assertTrue(stats.containsKey("sessionCount"));
        assertTrue(stats.containsKey("toolCount"));
    }

    @Test
    void testContinueSession() {
        mockLLM.setResponse(LLMResponse.builder()
            .content("Response")
            .usage(new TokenUsage(5, 10))
            .build());

        AgentHarness agent = AgentHarness.builder()
            .llmClient(mockLLM)
            .build();

        // First run
        agent.run("First message", "session-1").join();

        // Continue session
        var result = agent.continueSession("session-1", "Second message").join();

        assertNotNull(result);
        assertEquals("session-1", result.session().id());
    }

    @Test
    void testClearSession() {
        AgentHarness agent = AgentHarness.builder()
            .llmClient(mockLLM)
            .build();

        agent.getOrCreateSession("test-session");
        agent.clearSession("test-session");

        Session session = agent.getSession("test-session");
        assertNull(session);
    }

    @Test
    void testConfigPreservation() {
        HarnessConfig config = HarnessConfig.builder()
            .model("gpt-4o")
            .maxIterations(5)
            .toolTimeout(60.0)
            .build();

        AgentHarness agent = AgentHarness.builder()
            .config(config)
            .llmClient(mockLLM)
            .build();

        assertEquals("gpt-4o", agent.getConfig().getModel());
        assertEquals(5, agent.getConfig().getMaxIterations());
        assertEquals(60.0, agent.getConfig().getToolTimeout());
    }

    @Test
    void testActiveSkillNarrowsModelVisibleTools() {
        mockLLM.setResponse(LLMResponse.builder().content("hi").build());
        AgentHarness agent = AgentHarness.builder()
            .llmClient(mockLLM)
            .build();
        agent.registerTool(new MockTool("read", "read"));
        agent.registerTool(new MockTool("write", "write"));
        agent.registerTool(new MockTool("bash", "bash"));

        SkillMetadata meta = new SkillMetadata(
            "review", "1.0", List.of(), List.of("read"), List.of(), true);
        agent.getSkillRegistry().registerSkill(new Skill("review", meta, "body", null));
        assertTrue(agent.activateSkill("review"));

        agent.run("zzz-no-skill-match-987").join();

        List<String> exposed = mockLLM.getLastTools().stream()
            .map(LLMClient.ToolDefinition::name)
            .toList();
        assertEquals(List.of("read"), exposed);
    }

    @Test
    void testLoopEnforcesDefaultToolTimeout() {
        ScriptedLLMClient llm = new ScriptedLLMClient();
        llm.add(LLMResponse.builder()
            .content("")
            .stopReason(StopReason.TOOL_USE)
            .addToolCall(new ToolCall("call-1", "slow", Map.of()))
            .build());
        llm.add(LLMResponse.builder().content("done").build());

        AgentHarness agent = AgentHarness.builder()
            .llmClient(llm)
            .config(HarnessConfig.builder().toolTimeout(0.02).build())
            .build();
        agent.registerTool(new SlowHarnessTool(-1L, 10_000L));

        var result = agent.run("go").join();

        assertEquals("done", result.finalResponse());
        boolean timedOut = result.session().messages().stream()
            .filter(message -> "tool".equals(message.role()))
            .anyMatch(message -> String.valueOf(message.content()).contains("timed out"));
        assertTrue(timedOut, "tool result should report a timeout");
    }

    @Test
    void testPerToolTimeoutOverridesLoopDefault() {
        ScriptedLLMClient llm = new ScriptedLLMClient();
        llm.add(LLMResponse.builder()
            .content("")
            .stopReason(StopReason.TOOL_USE)
            .addToolCall(new ToolCall("call-1", "slow", Map.of()))
            .build());
        llm.add(LLMResponse.builder().content("done").build());

        AgentHarness agent = AgentHarness.builder()
            .llmClient(llm)
            .config(HarnessConfig.builder().toolTimeout(0.02).build())
            .build();
        agent.registerTool(new SlowHarnessTool(1000L, 200L));

        long start = System.currentTimeMillis();
        var result = agent.run("go").join();
        long elapsed = System.currentTimeMillis() - start;

        assertEquals("done", result.finalResponse());
        assertTrue(elapsed >= 150, "per-tool timeout should not be capped by loop default, elapsed=" + elapsed);
    }


    @Test
    void testDiscoveredSkillMatchesAndNarrowsTools() throws Exception {
        Path dir = Files.createTempDirectory("harness-skills");
        Files.writeString(dir.resolve("guarded.md"), """
            ---
            name: guarded
            description: Guarded skill
            tools:
              allowed: [read]
            triggers:
              keywords: [zz-audit-987]
            ---
            body
            """);

        AgentHarness agent = AgentHarness.builder()
            .llmClient(mockLLM)
            .build();
        agent.loadSkillsFromDir(dir);
        agent.registerTool(new MockTool("read", "read"));
        agent.registerTool(new MockTool("write", "write"));

        mockLLM.setResponse(LLMResponse.builder().content("ok").build());
        agent.run("please zz-audit-987").join();

        List<String> exposed = mockLLM.getLastTools().stream()
            .map(LLMClient.ToolDefinition::name)
            .toList();
        assertEquals(List.of("read"), exposed);
    }


    @Test
    void testStrictFalseDoesNotTouchGovernance() {
        AgentHarness agent = AgentHarness.builder()
            .llmClient(mockLLM)
            .build();

        assertNull(agent.governancePolicy());
    }

    @Test
    void testStrictTrueWithoutAgentIdFails() {
        AgentHarness agent = AgentHarness.builder()
            .llmClient(mockLLM)
            .config(HarnessConfig.builder().strict(true).build())
            .build();

        assertThrows(IllegalStateException.class, agent::governancePolicy);
    }

    @Test
    void testStrictTrueWithValidBlockAssembles() throws Exception {
        Path dir = Files.createTempDirectory("governed-skills");
        Path file = dir.resolve("governed.md");
        Files.writeString(file, """
            ---
            name: governed
            description: Governed skill
            tools:
              allowed: [read_api, aml, note]
            governance:
              agent_id: strict-agent-987
              version: 1.0.0
              approved_by: owner
              business_intent: intent
              owners:
                accountable: a
                technical: b
              tools:
                - name: read_api
                  capability: read
                  idempotent: true
                - name: aml
                  capability: write
                  idempotent: true
                - name: note
                  capability: write
                  idempotent: true
              workflow:
                shared_tools: [note]
                steps:
                  - id: collect
                    tools: [read_api]
                  - id: check
                    tools: [aml]
              limits:
                max_tool_calls_per_run: 40
            ---
            body
            """);

        AgentHarness agent = AgentHarness.builder()
            .llmClient(mockLLM)
            .config(HarnessConfig.builder()
                .strict(true)
                .governanceAgentId("strict-agent-987")
                .build())
            .build();
        agent.registerTool(new GovernedMockTool("read_api", "read", true));
        agent.registerTool(new GovernedMockTool("aml", "write", true));
        agent.registerTool(new GovernedMockTool("note", "write", true));
        agent.getSkillRegistry().registerSkill(Skill.fromFile(file));

        PolicySnapshot policy = agent.governancePolicy();

        assertNotNull(policy);
        assertEquals("strict-agent-987", policy.agentId());
        assertEquals(List.of("aml", "note", "read_api"),
            policy.toolNames().stream().sorted().toList());
    }

    @Test
    void testStrictTrueWithoutBlockFails() {
        AgentHarness agent = AgentHarness.builder()
            .llmClient(mockLLM)
            .config(HarnessConfig.builder()
                .strict(true)
                .governanceAgentId("missing-agent-987")
                .build())
            .build();

        assertThrows(IllegalStateException.class, agent::governancePolicy);
    }


    @Test
    void testStrictDeniesWhitelistedToolOutsidePolicy() throws Exception {
        Path dir = Files.createTempDirectory("governed-runtime");
        Path file = dir.resolve("guarded.md");
        Files.writeString(file, """
            ---
            name: guarded
            description: Guarded
            tools:
              allowed: [read_api]
            governance:
              agent_id: runtime-agent-987
              version: 1.0.0
              approved_by: owner
              business_intent: intent
              owners:
                accountable: a
                technical: b
              tools:
                - name: read_api
                  capability: read
                  idempotent: true
              workflow:
                steps:
                  - id: collect
                    tools: [read_api]
              limits: {}
            ---
            body
            """);

        ScriptedLLMClient llm = new ScriptedLLMClient();
        llm.add(LLMResponse.builder()
            .content("")
            .stopReason(StopReason.TOOL_USE)
            .addToolCall(new ToolCall("call-1", "write", Map.of()))
            .build());
        llm.add(LLMResponse.builder().content("done").build());

        AgentHarness agent = AgentHarness.builder()
            .llmClient(llm)
            .config(HarnessConfig.builder()
                .strict(true)
                .governanceAgentId("runtime-agent-987")
                .build())
            .build();
        CountingTool read = new GovernedCountingTool("read_api", "read", true);
        CountingTool write = new CountingTool("write");
        agent.registerTool(read);
        agent.registerTool(write);
        agent.getSkillRegistry().registerSkill(Skill.fromFile(file));

        var result = agent.run("go").join();

        assertEquals("done", result.finalResponse());
        assertEquals(0, write.calls);
    }

    @Test
    void testStrictRejectsUndeclaredToolCapability() throws Exception {
        Path dir = Files.createTempDirectory("undeclared");
        Path file = dir.resolve("guarded.md");
        Files.writeString(file, """
            ---
            name: guarded
            description: Guarded
            tools:
              allowed: [read_api]
            governance:
              agent_id: undeclared-agent-987
              version: 1.0.0
              approved_by: owner
              business_intent: intent
              owners:
                accountable: a
                technical: b
              tools:
                - name: read_api
                  capability: read
                  idempotent: true
              workflow:
                steps:
                  - id: collect
                    tools: [read_api]
              limits: {}
            ---
            body
            """);

        AgentHarness agent = AgentHarness.builder()
            .llmClient(mockLLM)
            .config(HarnessConfig.builder()
                .strict(true)
                .governanceAgentId("undeclared-agent-987")
                .build())
            .build();
        agent.registerTool(new MockTool("read_api", "read"));
        agent.getSkillRegistry().registerSkill(Skill.fromFile(file));

        assertThrows(IllegalStateException.class, agent::governancePolicy);
    }

    // -------------------------------------------------------------------------
    // Mock classes for testing
    // -------------------------------------------------------------------------

    static class MockLLMClient implements LLMClient {
        private LLMResponse response;
        private List<ToolDefinition> lastTools = List.of();

        public void setResponse(LLMResponse response) {
            this.response = response;
        }

        public List<ToolDefinition> getLastTools() {
            return lastTools;
        }

        @Override
        public LLMResponse call(List<Message> messages, List<ToolDefinition> tools, String systemPrompt) {
            this.lastTools = tools != null ? tools : List.of();
            return response != null ? response :
                LLMResponse.builder()
                    .content("Default response")
                    .usage(new TokenUsage(10, 10))
                    .build();
        }

        @Override
        public java.util.concurrent.CompletableFuture<LLMResponse> callAsync(List<Message> messages, List<ToolDefinition> tools, String systemPrompt) {
            return java.util.concurrent.CompletableFuture.completedFuture(call(messages, tools, systemPrompt));
        }

        @Override
        public void stream(List<Message> messages, List<ToolDefinition> tools, String systemPrompt, StreamCallback onChunk) {
            LLMResponse resp = call(messages, tools, systemPrompt);
            if (resp.content() != null) {
                onChunk.onChunk(resp.content());
            }
        }

        @Override
        public String modelName() {
            return "mock-model";
        }
    }

    static class MockTool implements Tool {
        private final String name;
        private final String description;

        MockTool(String name, String description) {
            this.name = name;
            this.description = description;
        }

        @Override
        public String name() { return name; }

        @Override
        public String description() { return description; }

        @Override
        public Map<String, Object> inputSchema() {
            return Map.of("type", "object", "properties", Map.of());
        }

        @Override
        public java.util.concurrent.CompletableFuture<ToolResult> execute(Map<String, Object> args, com.harness.core.ToolContext context) {
            return java.util.concurrent.CompletableFuture.completedFuture(
                ToolResult.success("mock-call", "Mock result", name())
            );
        }
    }

    static class MockHook implements com.harness.core.LifecycleHook {
        boolean executed = false;

        @Override
        public List<com.harness.core.HookPoint> hookPoints() {
            return List.of(com.harness.core.HookPoint.BEFORE_LLM_CALL);
        }

        @Override
        public com.harness.core.HookResult execute(com.harness.core.HookContext context) {
            executed = true;
            return com.harness.core.HookResult.continue_();
        }
    }

    static class ScriptedLLMClient implements LLMClient {
        private final List<LLMResponse> responses = new ArrayList<>();
        private int index = 0;

        void add(LLMResponse response) {
            responses.add(response);
        }

        @Override
        public LLMResponse call(List<Message> messages, List<ToolDefinition> tools, String systemPrompt) {
            if (index < responses.size()) {
                return responses.get(index++);
            }
            return LLMResponse.builder().content("done").build();
        }

        @Override
        public java.util.concurrent.CompletableFuture<LLMResponse> callAsync(
                List<Message> messages, List<ToolDefinition> tools, String systemPrompt) {
            return java.util.concurrent.CompletableFuture.completedFuture(call(messages, tools, systemPrompt));
        }

        @Override
        public void stream(List<Message> messages, List<ToolDefinition> tools,
                           String systemPrompt, StreamCallback onChunk) {
            LLMResponse resp = call(messages, tools, systemPrompt);
            if (resp.content() != null) {
                onChunk.onChunk(resp.content());
            }
        }

        @Override
        public String modelName() {
            return "scripted-model";
        }
    }

    static class SlowHarnessTool implements Tool {
        private final long timeoutMs;
        private final long delayMs;

        SlowHarnessTool(long timeoutMs, long delayMs) {
            this.timeoutMs = timeoutMs;
            this.delayMs = delayMs;
        }

        @Override
        public String name() { return "slow"; }

        @Override
        public String description() { return "slow"; }

        @Override
        public Map<String, Object> inputSchema() {
            return Map.of("type", "object", "properties", Map.of());
        }

        @Override
        public long timeoutMs() { return timeoutMs; }

        @Override
        public java.util.concurrent.CompletableFuture<ToolResult> execute(
                Map<String, Object> args, com.harness.core.ToolContext context) {
            return java.util.concurrent.CompletableFuture.supplyAsync(() -> {
                try {
                    Thread.sleep(delayMs);
                } catch (InterruptedException e) {
                    Thread.currentThread().interrupt();
                }
                return ToolResult.success("call-1", "slow done", name());
            });
        }
    }

    static class CountingTool implements Tool {
        private final String name;
        int calls;

        CountingTool(String name) {
            this.name = name;
        }

        @Override
        public String name() { return name; }

        @Override
        public String description() { return name; }

        @Override
        public Map<String, Object> inputSchema() {
            return Map.of("type", "object", "properties", Map.of());
        }

        @Override
        public long timeoutMs() { return 1000L; }

        @Override
        public java.util.concurrent.CompletableFuture<ToolResult> execute(
                Map<String, Object> args, com.harness.core.ToolContext context) {
            calls++;
            return java.util.concurrent.CompletableFuture.completedFuture(
                ToolResult.success("call-1", "ok", name));
        }
    }

    static class GovernedMockTool extends MockTool {
        private final String capability;
        private final boolean idempotent;

        GovernedMockTool(String name, String capability, boolean idempotent) {
            super(name, name);
            this.capability = capability;
            this.idempotent = idempotent;
        }

        @Override
        public String capability() { return capability; }

        @Override
        public Boolean idempotent() { return idempotent; }
    }

    static class GovernedCountingTool extends CountingTool {
        private final String capability;
        private final boolean idempotent;

        GovernedCountingTool(String name, String capability, boolean idempotent) {
            super(name);
            this.capability = capability;
            this.idempotent = idempotent;
        }

        @Override
        public String capability() { return capability; }

        @Override
        public Boolean idempotent() { return idempotent; }
    }
}
