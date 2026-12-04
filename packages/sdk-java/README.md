# Harness SDK Java

可内嵌的 AI Agent Harness 框架 - Java 实现

## 项目状态

✅ **99.5% 功能同步** - Python SDK → Java SDK

**已完成模块**：
- ✅ Core（AgentLoop, HarnessConfig, Tool 接口, Guardrails）
- ✅ LLM（Anthropic, OpenAI, Routing, Mock）
- ✅ MCP（STDIO, SSE 传输）
- ✅ Tools（Read, Write, Edit, Bash, Glob, Grep）
- ✅ Memory（MEMORY.md 管理, 向量存储）
- ✅ Skills（Skill 加载, 元数据发现）
- ✅ Security（沙箱, 验证, 审计）
- ✅ Triggers（CronTrigger, IntervalTrigger, TriggerManager）
- ✅ Connectors（GitHub, Slack, Webhook）
- ✅ Loop Engineering（GoalLoop, ParallelGoalExecutor, Automation）
- ✅ Orchestrator（WorkflowEngine, TeamOrchestrator, DependencyGraph）
- ✅ Governance（治理块 Schema/校验、strict 装配、运行期网关、审批、Kill Switch、事件、CLI）

**未实现（设计差异）**：
- Python `pytest_plugin`（Python 测试框架特有）
- Python `AsyncSQLiteSessionStore`（Java 使用同步 JDBC）

## 模块结构

```
harness-sdk-java/
├── harness-sdk-core/          # 核心模块（类型定义、Tool 接口、Guardrails）
│   ├── core/                  # HarnessConfig, AgentLoop, 生命周期钩子
│   ├── guardrails/            # PII 检测和内容安全
│   ├── recording/             # 录制工具（RecordingHarness 简单版）
│   ├── service/               # Spring Cloud 集成（服务发现、Redis 会话、错误处理）
│   ├── testing/               # 测试工具（MockHarness）
│   └── types/                 # 类型定义（LoopResult, ToolResult 等）
├── harness-sdk-llm/           # LLM 客户端（Anthropic、OpenAI、Routing）
├── harness-sdk-mcp/           # MCP 协议集成（STDIO、SSE）
├── harness-sdk-tools/         # 内置工具（Read, Write, Edit, Bash, Glob, Grep）
├── harness-sdk-memory/        # 记忆系统（MEMORY.md 管理、向量存储）
├── harness-sdk-skills/        # 技能系统（Skill 加载、渐进式加载）
├── harness-sdk-security/      # 安全模块（沙箱、验证、审计）
├── harness-sdk-guardrails/    # PII 检测和内容安全（独立模块）
├── harness-sdk-triggers/      # 触发器系统（CronTrigger, IntervalTrigger, TriggerManager）
├── harness-sdk-connectors/    # 外部系统集成（GitHub, Slack, Webhook）
├── harness-sdk-loop/          # Loop Engineering（GoalLoop, ParallelGoalExecutor, Automation）
├── harness-sdk-orchestrator/  # 工作流编排（WorkflowEngine, TeamOrchestrator）
├── harness-sdk-governance/    # 治理块（strict、网关、审批、Kill Switch、事件、CLI）
├── harness-sdk-integration/   # AgentHarness 入口类 + 测试工具（RecordingHarness 回放版）
├── harness-sdk-all/           # 聚合模块（单 JAR 包含所有依赖）
└── examples/                  # 示例代码
```

## 核心组件

### harness-sdk-core
- **类型定义**: Message, Session, ToolCall, ToolResult, LLMResponse, LoopResult, Chunk, ChunkType
- **HarnessConfig**: 统一配置管理，支持 Builder 模式
  - `provider()`: LLM 提供商（"anthropic", "openai", "auto"）
  - `baseUrl()`: 自定义 API 地址
  - `model()`: 模型名称
  - `maxIterations()`: 最大迭代次数
  - `toolTimeout()`: 工具超时时间
  - 子配置：SecurityConfig, CostControlConfig, ObservabilityConfig, StorageConfig, OffloadConfig, RoutingConfig
- **Tool 接口**: 工具抽象接口
  - `name()`: 工具名称
  - `description()`: 工具描述
  - `inputSchema()`: 参数 Schema
  - `execute()`: 异步执行
  - `validate()`: 参数验证
- **ToolRegistry**: 工具注册表，支持启用/禁用、分类管理
- **AgentLoop**: ReAct 执行引擎（位于 harness-sdk-integration）
- **生命周期钩子**: HookPoint, HookAction, HookContext, HookResult
- **Guardrails 模块**: PII 检测和内容安全
- **进度事件**: ProgressEvent, ProgressEventType
- **TokenCounter**: 基于 jtokkit 的 Token 计数
- **MockHarness**: 测试 Harness，支持预定义响应

### harness-sdk-governance
- **GovernanceBlock**: frontmatter `governance` 解析、29 条结构/治理校验（表达式规则 14/15/17/18）
- **PolicySnapshot**: 多块合成（工具交集、限额最严、审批并集）
- **GovernanceGateway**: 运行期判定（Kill Switch、白名单、审批、限额、约束、路径/主机、步骤/条件、重入）
- **ApprovalManager / ControlPlane / GovernanceEventLog**: 文件审批队列、Kill Switch、JSONL 事件（30 天保留）
- **GovernanceCli**: `check/approve/reject/suspend/resume/status/init`

### harness-sdk-integration
- **AgentHarness**: 统一 SDK 入口
  - `run(prompt)`: 执行 Agent
  - `run(prompt, sessionId)`: 指定会话 ID
  - `run(prompt, sessionId, onProgress)`: 带进度回调
  - `continueSession(sessionId, prompt)`: 继续会话
  - `runGoal(goal)`: 目标驱动执行
  - `runGoal(goal, sessionId)`: 带会话 ID 的目标驱动执行
  - `runGoal(goal, sessionId, onProgress, customVerifier)`: 完整参数的目标驱动执行
   - `runGoal(goalConfig, onProgress)`: 使用 GoalConfig 的目标驱动执行
   - `stream(prompt, onEvent)`: 流式执行 Agent，发射结构化 `StreamEvent` 信封
   - `stream(prompt, sessionId, onEvent)`: 带会话 ID 的流式执行
   - `streamGoal(goal, onEvent)`: 目标驱动流式执行（`goal_*` 信封）
   - `streamGoal(goal, sessionId, onEvent)` / `streamGoal(goalConfig, onEvent)`: 完整参数的流式目标执行
   - `registerTool(tool)`: 注册工具
  - `addHook(hook)`: 添加生命周期钩子
  - `fromEnv()`: 从环境变量创建（静态方法）
  - `listDiscoveredSkills()`: 列出已发现的技能元数据
  - `getAllSkills()`: 获取所有技能（完整内容）
  - `getMcpServerConfig(name)`: 获取 MCP 服务器配置
  - `getMcpServerTools(name)`: 获取 MCP 服务器工具
  - `getAllMcpTools()`: 获取所有 MCP 工具
 - **Builder 模式**: `AgentHarness.builder().config(config).addTool(tool).build()`

#### 流式输出（StreamEvent）

Java SDK 已对齐 Python SDK 的结构化流式信封 `StreamEvent`（`com.harness.core.StreamEvent`）。
每个事件携带 `source` / `category` / `seq` / `eventId` / `parentId`，用于组合消费与因果关联：

```java
AgentHarness agent = AgentHarness.builder().llmClient(client).build();

// 单 Agent 流式
agent.stream("实现用户登录", ev -> {
    if ("text".equals(ev.type())) System.out.print(ev.text());
}).join();

// 目标驱动流式（goal_start / goal_iteration / goal_verification / goal_done）
agent.streamGoal("实现用户登录：JWT + 密码加密 + 登录页", ev -> {
    System.out.println(ev.type() + " seq=" + ev.seq());
}).join();
```

`AgentLoop.streamRun()` 与 `GoalLoop.stream()` 为底层入口；`LLMClient.streamWithEvents(...)`
为默认封装（将 `stream()` 的文本分块包装为 `text` 事件）。

### harness-sdk-llm
- **AnthropicClient**: Claude API 客户端，支持自定义 baseUrl
- **OpenAIClient**: OpenAI/兼容 API 客户端
- **MockLLMClient**: 测试用 Mock 客户端，支持预定义响应
- **RoutingLLMClient**: 智能路由客户端，基于请求复杂度选择模型（高/低成本模型）
- **LlamaCppClient**: 嵌入式 GGUF 模型客户端（用于路由决策，需 llama.cpp JNI）

### harness-sdk-mcp
- **McpManager**: MCP 服务器管理器，支持多服务器连接
- **McpServerConfig**: 服务器配置（STDIO/SSE 传输）
- **McpToolWrapper**: MCP 工具包装器，适配 Harness Tool 接口
- **McpToolInfo**: MCP 工具元数据

### harness-sdk-tools
- **ReadTool**: 文件读取，支持行号、图片
- **WriteTool**: 文件写入
- **EditTool**: 文本替换
- **BashTool**: Shell 命令执行
- **GlobTool**: 文件模式匹配
- **GrepTool**: 内容搜索
- **UpdateCoreMemoryTool**: Agent 自主更新 Core Memory，支持内容提炼和去重

### harness-sdk-memory
- **MemoryFileManager**: MEMORY.md 文件管理，支持字符级去重检测
- **MemoryCategory**: 记忆类别枚举，支持 `getValue()` / `fromValue()` 方法
- **MemoryEntry**: 记忆条目
- **SessionManager**: 会话持久化
- **ContextCompressor**: 上下文压缩器，支持消息摘要和保留最近消息
- **CompressionConfig**: 压缩配置
- **CompressionResult**: 压缩结果
- **SystemPromptBuilder**: 动态系统提示组装，支持 AGENTS.md/MEMORY.md
- **SystemPromptConfig**: 系统提示配置
- **SystemPromptSource**: 系统提示源
- **VectorMemoryStore**: 语义搜索记忆存储，支持 Retrieval Strength 加权

### harness-sdk-skills
- **SkillRegistry**: 技能文件加载和管理
- **Skill**: 技能定义
- **SkillMetadata**: 技能元数据（描述、版本、工具、触发器）
- **SkillLoader**: 技能文件加载器，支持多路径搜索和自动发现
- **SkillInjector**: 技能注入器，将匹配的技能注入系统提示
- **InjectionConfig**: 注入配置
- **ProgressiveSkillLoader**: 渐进式技能加载器，三级加载（Frontmatter/Full/References）节省上下文

### harness-sdk-core/service
- **ServiceDiscovery**: 服务发现，支持 Nacos/Eureka/静态配置
- **RedisSessionStore**: Redis 分布式会话存储，支持 TTL 和分布式锁
- **RedisDistributedLock**: 分布式锁，支持 AutoCloseable
- **ServiceErrorHandler**: 统一错误处理，标准化 REST API 错误响应

### harness-sdk-core/testing
- **MockHarness**: 测试 Harness，支持预定义响应

### harness-sdk-core/recording
- **RecordingHarness**: 简单录制工具（录制 LLM 交互）
- **RecordingConfig**: 录制配置
- **RecordedInteraction**: 单条交互记录

### harness-sdk-integration/testing
- **RecordingHarness**: 完整录制/回放工具（支持从 JSON 文件回放）
- **RecordingConfig**: 录制配置

### harness-sdk-security
- **InputValidator**: 输入验证，检测注入模式
- **PromptInjectionDetector**: Prompt 注入检测
- **FileInputValidator**: 文件路径验证
- **SandboxExecutor**: 沙箱执行器
- **LightweightSandbox**: 轻量级沙箱
- **AuditLogger**: 审计日志
- **ResultSanitizer**: 输出脱敏

## 快速开始

```java
import com.harness.integration.AgentHarness;
import com.harness.core.HarnessConfig;
import com.harness.core.LLMClient;
import com.harness.llm.OpenAIClient;
import com.harness.types.LoopResult;
import com.harness.tools.ReadTool;
import com.harness.tools.GlobTool;

import java.util.List;

public class Example {
    public static void main(String[] args) {
        // 方式 1：使用 HarnessConfig 创建（推荐）
        HarnessConfig config = HarnessConfig.builder()
            .provider("openai")
            .baseUrl("https://api.openai.com/v1")
            .apiKey("your-api-key")
            .model("gpt-4o")
            .maxIterations(10)
            .build();

        AgentHarness agent = AgentHarness.builder()
            .config(config)
            .tools(List.of(new ReadTool(), new GlobTool()))
            .build();

        LoopResult result = agent.run("分析当前目录").join();
        System.out.println(result.content());

        // 方式 2：直接传入 LLMClient
        OpenAIClient llmClient = new OpenAIClient(
            "your-api-key",
            "https://api.openai.com/v1",
            "gpt-4o"
        );

        AgentHarness agent2 = AgentHarness.builder()
            .llmClient(llmClient)
            .addTool(new ReadTool())
            .build();

        // 方式 3：从环境变量自动配置
        HarnessConfig configFromEnv = HarnessConfig.fromEnv();
        AgentHarness agent3 = AgentHarness.builder()
            .config(configFromEnv)
            .build();
    }
}
```

## 构建

### 使用 Snap Gradle（推荐）

```bash
# 构建所有模块
snap run gradle build

# 跳过测试构建
snap run gradle build -x test

# 只构建核心模块
snap run gradle :harness-sdk-core:build

# 查看所有可用模块
snap run gradle projects
```

### 可用模块

| 模块 | 说明 |
|------|------|
| `harness-sdk-core` | 核心模块（类型定义、HarnessConfig、Tool 接口、Guardrails） |
| `harness-sdk-llm` | LLM 客户端（Anthropic、OpenAI、Routing） |
| `harness-sdk-mcp` | MCP 协议集成（STDIO、SSE） |
| `harness-sdk-tools` | 内置工具（Read, Write, Edit, Bash, Glob, Grep） |
| `harness-sdk-memory` | 记忆系统（MEMORY.md 管理、向量存储） |
| `harness-sdk-skills` | 技能系统（Skill 加载、渐进式加载） |
| `harness-sdk-security` | 安全模块（沙箱、验证、审计） |
| `harness-sdk-guardrails` | PII 检测和内容安全 |
| `harness-sdk-triggers` | 触发器系统（CronTrigger, IntervalTrigger, TriggerManager） |
| `harness-sdk-connectors` | 外部系统集成（GitHub, Slack, Webhook） |
| `harness-sdk-loop` | Loop Engineering（GoalLoop, ParallelGoalExecutor, Automation, Worktree） |
| `harness-sdk-orchestrator` | 工作流编排（WorkflowEngine, TeamOrchestrator, DependencyGraph） |
| `harness-sdk-integration` | AgentHarness 入口类 + 完整测试工具 |
| `harness-sdk-all` | **聚合模块**（单 JAR 包含所有依赖，推荐使用） |

### 发布到 Maven Local

```bash
# 发布所有模块到本地 Maven 仓库
snap run gradle publishToMavenLocal

# 发布后可在 ~/.m2/repository/com/harness/ 找到
```

### 构建 JAR 包

每个模块构建后会生成 JAR 包：

```bash
# 构建所有模块的 JAR
snap run gradle build

# JAR 输出位置
# harness-sdk-core/build/libs/harness-sdk-core-*.jar
# harness-sdk-llm/build/libs/harness-sdk-llm-*.jar
# ...
```

## 使用 SDK-Java

### 快速开始（推荐：使用聚合模块）

```xml
<!-- Maven：单依赖包含所有模块 -->
<dependency>
    <groupId>com.harness</groupId>
    <artifactId>harness-sdk-all</artifactId>
    <version>1.0.0</version>
</dependency>
```

```groovy
// Gradle：单依赖包含所有模块
implementation 'com.harness:harness-sdk-all:1.0.0'
```

### Maven 依赖

```xml
<!-- 核心模块（必需） -->
<dependency>
    <groupId>com.harness</groupId>
    <artifactId>harness-sdk-core</artifactId>
    <version>1.0.0</version>
</dependency>

<!-- LLM 客户端（必需，包含 Anthropic、OpenAI、Mock、Routing） -->
<dependency>
    <groupId>com.harness</groupId>
    <artifactId>harness-sdk-llm</artifactId>
    <version>1.0.0</version>
</dependency>

<!-- 内置工具（可选） -->
<dependency>
    <groupId>com.harness</groupId>
    <artifactId>harness-sdk-tools</artifactId>
    <version>1.0.0</version>
</dependency>

<!-- MCP 协议支持（可选） -->
<dependency>
    <groupId>com.harness</groupId>
    <artifactId>harness-sdk-mcp</artifactId>
    <version>1.0.0</version>
</dependency>

<!-- 记忆系统（可选） -->
<dependency>
    <groupId>com.harness</groupId>
    <artifactId>harness-sdk-memory</artifactId>
    <version>1.0.0</version>
</dependency>

<!-- 技能系统（可选） -->
<dependency>
    <groupId>com.harness</groupId>
    <artifactId>harness-sdk-skills</artifactId>
    <version>1.0.0</version>
</dependency>

<!-- 安全模块（可选） -->
<dependency>
    <groupId>com.harness</groupId>
    <artifactId>harness-sdk-security</artifactId>
    <version>1.0.0</version>
</dependency>

<!-- PII 检测和内容安全（可选） -->
<dependency>
    <groupId>com.harness</groupId>
    <artifactId>harness-sdk-guardrails</artifactId>
    <version>1.0.0</version>
</dependency>

<!-- 触发器系统（可选） -->
<dependency>
    <groupId>com.harness</groupId>
    <artifactId>harness-sdk-triggers</artifactId>
    <version>1.0.0</version>
</dependency>

<!-- 外部系统集成（可选） -->
<dependency>
    <groupId>com.harness</groupId>
    <artifactId>harness-sdk-connectors</artifactId>
    <version>1.0.0</version>
</dependency>

<!-- Loop Engineering（可选） -->
<dependency>
    <groupId>com.harness</groupId>
    <artifactId>harness-sdk-loop</artifactId>
    <version>1.0.0</version>
</dependency>

<!-- 工作流编排（可选） -->
<dependency>
    <groupId>com.harness</groupId>
    <artifactId>harness-sdk-orchestrator</artifactId>
    <version>1.0.0</version>
</dependency>

<!-- 聚合模块（推荐：单依赖包含所有模块） -->
<dependency>
    <groupId>com.harness</groupId>
    <artifactId>harness-sdk-all</artifactId>
    <version>1.0.0</version>
</dependency>
```

### Gradle 依赖

```groovy
// 核心模块（必需）
implementation 'com.harness:harness-sdk-core:1.0.0'

// LLM 客户端（必需，包含 Anthropic、OpenAI、Mock、Routing）
implementation 'com.harness:harness-sdk-llm:1.0.0'

// 内置工具（可选）
implementation 'com.harness:harness-sdk-tools:1.0.0'

// MCP 协议支持（可选）
implementation 'com.harness:harness-sdk-mcp:1.0.0'

// 记忆系统（可选）
implementation 'com.harness:harness-sdk-memory:1.0.0'

// 技能系统（可选）
implementation 'com.harness:harness-sdk-skills:1.0.0'

// 安全模块（可选）
implementation 'com.harness:harness-sdk-security:1.0.0'

// PII 检测和内容安全（可选）
implementation 'com.harness:harness-sdk-guardrails:1.0.0'

// 触发器系统（可选）
implementation 'com.harness:harness-sdk-triggers:1.0.0'

// 外部系统集成（可选）
implementation 'com.harness:harness-sdk-connectors:1.0.0'

// Loop Engineering（可选）
implementation 'com.harness:harness-sdk-loop:1.0.0'

// 工作流编排（可选）
implementation 'com.harness:harness-sdk-orchestrator:1.0.0'

// 聚合模块（推荐：单依赖包含所有模块）
implementation 'com.harness:harness-sdk-all:1.0.0'
```

### 环境变量配置

```bash
# OpenAI 兼容的第三方提供者（推荐）
export OPENAI_API_KEY=your-api-key
export OPENAI_BASE_URL=https://api.your-provider.com/v1  # 可选，默认 OpenAI

# Harness 配置
export HARNESS_MODEL=gpt-4o
export HARNESS_PROVIDER=openai  # 或 anthropic/auto
export HARNESS_MAX_ITERATIONS=10
```

**支持的环境变量**：
| 变量 | 说明 | 默认值 |
|------|------|--------|
| `OPENAI_API_KEY` | OpenAI API Key（推荐，兼容任意第三方） | - |
| `ANTHROPIC_API_KEY` | Anthropic API Key | - |
| `HARNESS_MODEL` | 模型名称 | `gpt-4o` |
| `HARNESS_PROVIDER` | 提供商 | `auto` |
| `HARNESS_BASE_URL` | 自定义 API 端点 | - |
| `HARNESS_MAX_ITERATIONS` | 最大迭代次数 | `10` |
| `HARNESS_SYSTEM_PROMPT` | 系统提示词 | - |
| `HARNESS_MEMORY_DIR` | 记忆目录 | `.harness/memory` |
| `HARNESS_SANDBOX_WORKSPACE` | 沙箱工作区 | 当前目录 |

**从环境变量创建 Agent**：

```java
// 方式 1：使用 HarnessConfig.fromEnv()
HarnessConfig config = HarnessConfig.fromEnv();
AgentHarness agent = AgentHarness.builder()
    .config(config)
    .build();

// 方式 2：使用静态方法（推荐）
AgentHarness agent = AgentHarness.fromEnv();

// 方式 3：带工具
AgentHarness agent = AgentHarness.fromEnv(List.of(new ReadTool()));
```

### 基本用法

```java
import com.harness.integration.AgentHarness;
import com.harness.core.HarnessConfig;
import com.harness.types.LoopResult;
import com.harness.tools.ReadTool;
import com.harness.tools.GlobTool;

import java.util.List;

public class Example {
    public static void main(String[] args) {
        // 方式 1：使用 HarnessConfig（推荐）
        HarnessConfig config = HarnessConfig.builder()
            .provider("openai")
            .baseUrl("https://api.openai.com/v1")
            .apiKey("your-api-key")
            .model("gpt-4o")
            .maxIterations(10)
            .toolTimeout(30.0)
            .systemPrompt("你是一个有帮助的 AI 助手")
            .build();

        AgentHarness agent = AgentHarness.builder()
            .config(config)
            .tools(List.of(new ReadTool(), new GlobTool()))
            .build();

        LoopResult result = agent.run("分析当前目录下的 Java 文件").join();
        System.out.println(result.content());

        // 方式 2：使用第三方 OpenAI 兼容接口
        HarnessConfig customConfig = HarnessConfig.builder()
            .provider("openai")
            .baseUrl("https://api.your-provider.com/v1")
            .apiKey("your-api-key")
            .model("your-model-name")
            .build();

        AgentHarness agent2 = AgentHarness.builder()
            .config(customConfig)
            .build();

        // 方式 3：从环境变量自动配置
        // 需要设置 OPENAI_API_KEY（推荐）或 ANTHROPIC_API_KEY
        HarnessConfig configFromEnv = HarnessConfig.fromEnv();
        AgentHarness agent3 = AgentHarness.builder()
            .config(configFromEnv)
            .build();
    }
}
```

### 进度回调

AgentHarness 支持通过进度回调监控执行过程：

```java
import com.harness.types.ProgressEvent;

agent.run("分析项目结构", null, progress -> {
    if (progress instanceof ProgressEvent event) {
        System.out.println("[" + event.type() + "] " + event.message());
    }
}).join();
```

### 工具验证（Tool Verification）

工具验证提供客观、确定性的目标验证方式，通过运行测试、Lint、类型检查等命令来验证目标是否达成。

#### 基础用法

```java
import com.harness.loop.types.GoalConfig;
import com.harness.loop.types.GoalResult;
import com.harness.loop.types.VerificationMethod;
import com.harness.loop.types.ToolVerificationConfig;

// Python 项目验证
ToolVerificationConfig pythonConfig = ToolVerificationConfig.builder()
    .addCommand("pytest", "pytest", "tests/", "-v")
    .addCommand("mypy", "mypy", "src/")
    .addCommand("ruff", "ruff", "check", "src/")
    .build();

GoalConfig config = GoalConfig.builder()
    .description("修复所有类型错误")
    .verificationMethod(VerificationMethod.TOOL)
    .toolVerificationConfig(pythonConfig)
    .build();

GoalResult result = agent.runGoal(config, null).join();

if (result.getStatus().isAchieved()) {
    System.out.println("目标达成！");
}
```

#### 预设配置

SDK 提供常用项目的预设验证配置：

```java
// Python 项目（pytest + mypy + ruff）
ToolVerificationConfig pythonConfig = ToolVerificationConfig.pythonDefaults();

// Python 项目（自定义路径）
ToolVerificationConfig pythonConfig = ToolVerificationConfig.pythonProject("tests/", "src/");

// Java/Gradle 项目
ToolVerificationConfig gradleConfig = ToolVerificationConfig.gradleDefaults();

// Java/Maven 项目
ToolVerificationConfig mavenConfig = ToolVerificationConfig.mavenDefaults();

// Node.js/npm 项目
ToolVerificationConfig npmConfig = ToolVerificationConfig.npmDefaults();
```

#### 自定义命令

```java
ToolVerificationConfig config = ToolVerificationConfig.builder()
    .addCommand("unit-tests", "pytest", "tests/unit/", "-v")
    .addCommand("integration-tests", "pytest", "tests/integration/", "-v")
    .addCommand("type-check", "mypy", "src/")
    .workingDirectory("./project")
    .timeoutSeconds(600)   // 10 分钟
    .failFast(true)        // 第一个失败就停止
    .build();
```

#### 参数说明

| 参数 | 类型 | 默认值 | 说明 |
|-----|------|-------|------|
| `commands` | `List<VerificationCommand>` | 必填 | 验证命令列表 |
| `workingDirectory` | `String` | `"."` | 命令执行目录 |
| `timeoutSeconds` | `int` | `300` | 每个命令的超时时间 |
| `failFast` | `boolean` | `true` | 是否在第一个失败时停止 |
| `continueOnWarning` | `boolean` | `false` | 警告时是否继续 |

#### 验证方法对比

| 验证方法 | 说明 | 使用场景 |
|---------|------|---------|
| `LLM` | 让 LLM 判断目标是否达成 | 主观目标、文档生成、分析任务 |
| `CUSTOM` | 用户提供的验证函数 | 自定义逻辑、外部系统检查 |
| `TOOL` | 运行测试/Lint/类型检查 | 代码修复、测试覆盖率、重构验证 |

### 添加自定义工具

```java
import com.harness.core.Tool;
import com.harness.core.ToolContext;
import com.harness.core.ToolCategory;
import com.harness.core.ValidationResult;
import com.harness.types.ToolResult;

import java.util.List;
import java.util.Map;
import java.util.concurrent.CompletableFuture;

public class MyTool implements Tool {

    @Override
    public String name() {
        return "my_tool";
    }

    @Override
    public String description() {
        return "我的自定义工具";
    }

    @Override
    public Map<String, Object> inputSchema() {
        return Map.of(
            "type", "object",
            "properties", Map.of(
                "input", Map.of("type", "string", "description", "输入参数")
            ),
            "required", List.of("input")
        );
    }

    @Override
    public ToolCategory category() {
        return ToolCategory.GENERAL;
    }

    @Override
    public ValidationResult validate(Map<String, Object> args) {
        if (!args.containsKey("input")) {
            return ValidationResult.invalid("input is required");
        }
        return ValidationResult.valid();
    }

    @Override
    public CompletableFuture<ToolResult> execute(Map<String, Object> args, ToolContext context) {
        String input = (String) args.get("input");
        String toolCallId = context != null ? context.toolCallId() : "";

        // 使用 Builder 创建结果
        ToolResult result = ToolResult.builder()
            .toolCallId(toolCallId)
            .content("处理结果: " + input)
            .toolName(name())
            .build();

        return CompletableFuture.completedFuture(result);
    }
}

// 使用
AgentHarness agent = AgentHarness.builder()
    .config(HarnessConfig.builder()
        .provider("openai")
        .apiKey("your-api-key")
        .model("gpt-4o")
        .build())
    .addTool(new MyTool())
    .build();
```

### 更多示例

完整示例代码见：
- `examples/SimpleTest.java` - 基础用法
- `harness-sdk-integration/src/test/java/com/harness/integration/SdkFeatureDemoRealApi.java` - 27 个功能演示

## 依赖

| 依赖 | 版本 | 用途 |
|------|------|------|
| anthropic-java | 2.40.1 | Anthropic Claude API |
| openai-java | 4.39.1 | OpenAI 兼容 API |
| mcp-java-sdk | 0.5.0 | MCP 协议 |
| jtokkit | 1.0.0 | Token 计数 |
| jackson | 2.17.0 | JSON 处理 |
| slf4j | 2.0.0 | 日志接口 |

## 文档

详细设计文档请见 [docs/](docs/) 目录。