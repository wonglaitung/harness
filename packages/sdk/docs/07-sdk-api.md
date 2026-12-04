# 07 - SDK API 参考

## 概述

本文档提供 Harness SDK 的完整 API 参考。SDK 以 `harness` 包名发布，所有公共 API 通过 `harness/__init__.py` 导出。

## 公共 API 导出

```python
from harness import (
    # 核心 SDK
    AgentHarness,
    HarnessConfig,
    SecurityConfig,
    CostControlConfig,
    ObservabilityConfig,
    StorageConfig,
    RoutingConfig,  # CPU Router 配置

    # 模型预设
    ModelPreset,
    MODEL_PRESETS,
    CONTEXT_LEVELS,
    DEFAULT_PRESET,
    get_model_preset,
    parse_context_window,
    get_default_output_tokens,

    # LLM
    LLMClient,
    LLMConfig,
    AnthropicClient,
    OpenAIClient,
    MockLLMClient,
    EmbeddedLlamaClient,  # 嵌入式 Llama 客户端
    RoutingLLMClient,     # 路由 LLM 客户端

    # 内置工具
    ReadTool,
    WriteTool,
    EditTool,
    GlobTool,
    GrepTool,
    BashTool,
    WebSearchTool,
    WebFetchTool,
    UpdateCoreMemoryTool,  # 核心记忆更新工具

    # 浏览器工具（可选：需要 playwright）
    BrowserManager,
    BrowserNavigateTool,
    BrowserClickTool,
    BrowserTypeTool,
    BrowserScreenshotTool,
    BrowserExtractTool,
    BrowserWaitTool,
    BrowserCloseTool,
    get_browser_tools,

    # 权限系统
    PermissionSet,

    # 流式处理
    StreamingConfig,
    StreamingHandler,
    StreamingStats,

    # 核心类型
    Message,
    Session,
    StreamEvent,
    ToolCall,
    ToolResult,
    TokenUsage,
    LoopResult,
    LoopSnapshot,
    LoopState,

    # 成本控制
    CostConfig,
    CostController,
    CostStorage,
    InMemoryCostStorage,
    BudgetStatus,
    UserBudgetStatus,
    GlobalBudgetStatus,
    UserUsage,
    BudgetExceededError,
    UserBudgetExceededError,
    GlobalBudgetExceededError,
    DocumentTooLargeError,  # 文档大小超限异常

    # 进度事件
    ProgressEvent,
    ProgressEventType,
    ProgressCallback,
    ProgressFormatter,
    create_progress_handler,

    # 技能
    Skill,
    SkillTrigger,
    SkillTools,
    SkillRegistry,
    SkillInjector,
    SkillLoader,
    InjectionConfig,
    ProgressiveSkillLoader,
    SkillMetadata,
    LoadingLevel,

    # 安全
    SandboxExecutor,
    LightweightSandbox,
    InputValidator,
    PromptInjectionDetector,
    AuditLogger,
    AuditLogEntry,
    ResultSanitizer,
    SanitizationRule,

    # MCP
    MCPTransport,
    StdioTransport,
    HTTPTransport,
    MCPClient,
    MCPTool,
    MCPServerInfo,
    MCPManager,
    MCPServerConfig,
    MCPToolWrapper,

    # 会话存储
    SessionStore,
    FileSessionStore,
    SQLiteSessionStore,
    AsyncSQLiteSessionStore,

    # 可观测性
    ObservabilityManager,
    ObservabilityConfig,
    setup_observability,

    # 生命周期钩子 (P0)
    HookPoint,
    HookAction,
    HookContext,
    HookResult,
    LifecycleHook,
    HookManager,
    LoggingHook,
    AbortOnDangerousToolHook,
    MaxToolCallsHook,
    ConfirmationHook,
    ConfirmationResult,
    get_trust_key,

    # 动态系统提示 (P0)
    SystemPromptSource,
    SystemPromptConfig,
    SystemPromptBuilder,
    discover_project_context,

    # Ralph Loop (P1)
    RalphLoopConfig,
    RalphLoopHook,

    # Sub-Agent 管理 (P1)
    SubAgentConfig,
    SubAgentStatus,
    SubAgentResult,
    SubAgentManager,

    # 自验证 (P2)
    SelfVerificationConfig,
    SelfVerificationHook,

    # MEMORY.md 标准 (P2)
    MemoryFileManager,
    MemoryEntry,
    MemoryCategory,
    MemorySource,
    MemorySections,
    create_default_memory,

    # 向量存储 (P2)
    VectorMemoryStore,
    VectorMemoryConfig,
    VectorSearchResult,
    SimpleInMemoryVectorStore,
    MockEmbeddingModel,

    # Loop Engineering (P0)
    GoalConfig,
    GoalResult,
    GoalStatus,
    GoalVerifier,
    GoalLoop,
    VerificationMethod,
    VerificationRecord,
    VerificationResult,
    ToolVerificationConfig,
    VerificationCommand,
    CommandResult,

    # Automation (P0 - Phase 2)
    Automation,
    AutomationConfig,
    AutomationResult,
    AutomationStatus,

    # Trigger System (P0 - Phase 2)
    Trigger,
    CronTrigger,
    IntervalTrigger,
    TriggerManager,
    TriggerType,
    TriggerState,
    TriggerEvent,
    TriggerAction,
)
```

## AgentHarness

AgentHarness 是 SDK 的主入口，提供完整的 Agent 运行时。

### 构造函数

```python
class AgentHarness:
    def __init__(
        self,
        model: str = "gpt-4o",    # 模型名称
        api_key: str | None = None,           # API 密钥（或设置环境变量）
        provider: str = "anthropic",          # LLM 提供商 - "anthropic", "openai", 或 "custom"
        base_url: str | None = None,          # 自定义 API 端点（用于本地 LLM、Azure 等）
        tools: list[Tool] | None = None,      # 可用的工具列表
        config: HarnessConfig | None = None,  # 完整配置对象
        llm_client: LLMClient | None = None,  # 自定义 LLM 客户端实例（覆盖提供商检测）
        **kwargs,                             # 其他配置选项
    )
```

### Provider 自动检测

`HarnessConfig.provider` 默认为 `"auto"`，此时 SDK 根据 `model` 名称自动检测提供商。
但 `AgentHarness.__init__` 的 `provider` 参数默认值为 `"anthropic"`——这意味着在直接构造
`AgentHarness` 时，自动检测**不会发生**，SDK 会按 `provider="anthropic"` 创建客户端。

因此：

- `AgentHarness(model="gpt-4o")` → 正常（anthropic 默认匹配）
- `AgentHarness(model="gpt-4o")` → **错误**，会被当作 Anthropic 客户端调用。请显式设置
  `provider="openai"`（或 `AgentHarness(config=HarnessConfig(model="gpt-4o"))`，此时 `provider="auto"` 会正确检测）
- 想对任何模型启用自动检测：`AgentHarness(model="gpt-4o", provider="auto")` 或
  `AgentHarness(config=HarnessConfig(model="gpt-4o", provider="auto"))`

| model 前缀 | provider |
|------------|----------|
| `claude-*` | `anthropic` |
| `gpt-*`, `o1-*`, `o3-*` | `openai` |
| 其他 | `openai`（通过 `base_url` 使用兼容 API） |

### 核心方法

#### run() - 执行任务

```python
async def run(
    self,
    prompt: str | list[dict[str, Any]],  # 用户输入（支持多模态 list[dict]）
    session_id: str | None = None,   # 会话 ID（用于对话连续性）
    on_progress: ProgressCallback | None = None, # 进度事件回调
    verbose: bool = False,           # 如果为 True，在控制台打印进度
    **kwargs,                        # 其他选项
) -> LoopResult:
    """执行 Agent 任务，返回 LoopResult"""
```

#### run_sync() - 同步执行

```python
def run_sync(
    self,
    prompt: str,
    session_id: str | None = None,
    **kwargs,
) -> LoopResult:
    """同步版本的 run()

    注意：不能在 async 上下文中调用。如果需要异步执行，使用 await agent.run()
    """
```

**事件循环检测**：使用语义化 API 检测运行中的事件循环：

```python
# 内部实现
try:
    asyncio.get_running_loop()
except RuntimeError:
    # 无运行中的循环 → 安全执行
    return asyncio.run(self.run(...))
else:
    # 有运行中的循环 → 禁止同步调用
    raise RuntimeError("run_sync() cannot be called from async context")
```

**注意**：不要依赖字符串匹配检测事件循环（如检查异常消息），这在不同 Python 版本中可能不稳定。

#### stream() - 流式执行

```python
async def stream(
    self,
    prompt: str,                     # 用户输入
    session_id: str | None = None,   # 会话 ID（用于对话连续性）
    on_chunk: Callable[[str], None] | None = None, # 每个文本块的回调（已弃用，优先使用 StreamEvent）
    on_progress: ProgressCallback | None = None, # 进度事件回调
    verbose: bool = False,           # 如果为 True，在控制台打印进度
) -> AsyncIterator[StreamEvent]:
    """流式执行 Agent 任务，逐步返回结构化事件
    
    每个事件包含结构化信封 (source/category/seq/event_id/parent_id)，
    对齐业界实践 (LangGraph/CrewAI/OpenAI SDK)。
    
    事件类型:
    - type="text": 文本块 (source="agent", category="text")
    - type="done": 流完成 (携带 tool_calls 和 usage)
    - type="error": 错误事件
    
    工具调用在内部处理，不会流式传输。
    """
```

#### stream_goal() - 目标驱动流式执行

```python
async def stream_goal(
    self,
    goal: str,                        # 目标描述
    session_id: str | None = None,   # 会话 ID（用于对话连续性）
    success_criteria: str | None = None,  # 成功标准
    custom_verifier: Callable | None = None,  # 自定义验证函数
    max_iterations: int = 50,        # 最大迭代次数
    max_context_resets: int = 5,     # 最大上下文重置次数
    timeout_seconds: int = 3600,     # 超时时间（秒）
    workspace_dir: str = ".",        # 工作目录
    on_progress: ProgressCallback | None = None,  # 进度回调
    **kwargs,                        # 其他 GoalConfig 选项
) -> AsyncIterator[StreamEvent]:
    """目标驱动流式执行：Agent 自主运行直到目标达成

    事件类型:
    - type="goal_start": 目标开始 (source="goal_loop", category="lifecycle")
    - type="text": 文本块 (source="agent", category="text")
    - type="goal_iteration": 迭代完成 (source="goal_loop", category="lifecycle")
    - type="goal_verification": 验证结果 (source="goal_loop", category="verification")
    - type="goal_done": 目标完成/终止 (source="goal_loop", category="lifecycle")
    
    示例：
        async for event in agent.stream_goal("修复所有类型错误"):
            if event.type == "text":
                print(event.text, end="", flush=True)
            elif event.type == "goal_done":
                result = event.goal_result
                if result.status == GoalStatus.ACHIEVED:
                    print(f"目标达成，共 {result.total_iterations} 轮迭代")
    """
```

#### run_goal() - 目标驱动执行

```python
async def run_goal(
    self,
    goal: str,                        # 目标描述
    session_id: str | None = None,   # 会话 ID（用于对话连续性）
    success_criteria: str | None = None,  # 成功标准
    custom_verifier: Callable | None = None,  # 自定义验证函数
    max_iterations: int = 50,        # 最大迭代次数
    max_context_resets: int = 5,     # 最大上下文重置次数
    timeout_seconds: int = 3600,     # 超时时间（秒）
    workspace_dir: str = ".",        # 工作目录
    **kwargs,                        # 其他 GoalConfig 选项
) -> GoalResult:
    """目标驱动执行：Agent 自主运行直到目标达成
    
    示例：
        result = await agent.run_goal("修复所有类型错误")
        if result.status == GoalStatus.ACHIEVED:
            print(f"目标达成，共 {result.total_iterations} 轮迭代")
        
        # 保持会话连续性
        result = await agent.run_goal(
            goal="继续优化代码",
            session_id="my-session",  # 使用相同的会话
        )
    """
```

详见 [10-loop-engineering.md](./10-loop-engineering.md)。

#### tool() - 注册工具装饰器

```python
def tool(
    self,
    name: str | None = None,          # 工具名称（默认使用函数名）
    description: str | None = None,   # 工具描述（默认使用函数文档字符串）
) -> Callable:
    """装饰器：将函数注册为工具
    
    示例：
        @agent.tool(description="Say hello")
        def hello(name: str) -> str:
            return f"Hello, {name}!"
    """
```

#### 钩子注册说明

钩子通过继承 `LifecycleHook` 类并使用 `add_hook()` 方法注册：

```python
from harness.core.hooks import LifecycleHook, HookPoint, HookContext, HookResult

class MyHook(LifecycleHook):
    @property
    def hook_points(self):
        return [HookPoint.BEFORE_TOOL_EXECUTE]
    
    async def execute(self, ctx: HookContext) -> HookResult:
        # 钩子逻辑
        return HookResult.continue_()

# 注册钩子（使用公开 API）
agent.add_hook(MyHook())
```

#### add_hook() - 注册生命周期钩子

```python
def add_hook(
    self,
    hook: LifecycleHook,
    points: list[HookPoint] | None = None,
) -> None:
    """注册生命周期钩子

    钩子允许在关键执行点注入自定义逻辑：
    - LLM 调用前后
    - 工具执行前后
    - 错误发生时
    - 循环开始/结束时

    Args:
        hook: 钩子实例（LifecycleHook 子类）
        points: 指定钩子点（默认使用 hook.hook_points）
    """
```

#### remove_hook() - 移除生命周期钩子

```python
def remove_hook(self, hook: LifecycleHook) -> None:
    """移除已注册的生命周期钩子"""
```

#### create_snapshot() - 创建执行快照

```python
def create_snapshot(
    self,
    session_id: str | None = None,
    iteration: int = 0,
) -> LoopSnapshot:
    """创建当前循环状态的快照

    快照可用于保存进度并稍后恢复执行。

    Args:
        session_id: 会话 ID（None 则使用当前会话）
        iteration: 当前迭代次数

    Returns:
        LoopSnapshot 捕获当前状态

    Example:
        snapshot = agent.create_snapshot(session_id="my-session")
        snapshot_dict = snapshot.to_dict()  # 可序列化保存
    """
```

#### restore_from_snapshot() - 从快照恢复执行

```python
async def restore_from_snapshot(
    self,
    snapshot: LoopSnapshot,
    on_progress: ProgressCallback | None = None,
) -> LoopResult:
    """从快照恢复执行

    允许继续之前中断的执行。

    Args:
        snapshot: 要恢复的快照
        on_progress: 进度回调

    Returns:
        LoopResult 恢复执行的结果

    Example:
        # 从保存的快照恢复
        snapshot = LoopSnapshot.from_dict(saved_data)
        result = await agent.restore_from_snapshot(snapshot)
    """
```

#### register_tool() - 注册工具

```python
def register_tool(
    self,
    tool: Tool,
) -> None:
    """注册 Tool 实例"""
```

### MCP 方法

```python
async def add_mcp_server(
    self,
    name: str,
    command: str | None = None,  # Stdio 传输
    url: str | None = None,       # HTTP 传输
    config: dict | None = None,   # 服务器配置
) -> MCPServerInfo:
    """添加并连接 MCP 服务器
    
    Args:
        name: 服务器名称
        command: Stdio 命令（如 "mcp-server-filesystem"）
        url: HTTP URL（用于 HTTP 传输）
        config: 完整服务器配置字典
    
    Returns:
        连接后的服务器信息
    """

def remove_mcp_server(self, name: str) -> bool:
    """移除 MCP 服务器配置"""

async def disconnect_mcp_server(self, name: str) -> bool:
    """断开 MCP 服务器连接"""

async def connect_mcp_servers(self) -> dict[str, MCPServerInfo]:
    """连接所有已配置的 MCP 服务器"""

def list_mcp_servers(self) -> list[str]:
    """列出所有已配置的 MCP 服务器名称"""

def list_connected_mcp_servers(self) -> list[str]:
    """列出已连接的 MCP 服务器"""

def get_mcp_server_config(self, name: str) -> MCPServerConfig | None:
    """获取 MCP 服务器配置"""

def get_mcp_server_tools(self, name: str) -> list:
    """获取指定 MCP 服务器的工具列表"""

def get_all_mcp_tools(self) -> list:
    """获取所有已连接 MCP 服务器的工具"""
```

#### MCP 使用示例

```python
from harness import AgentHarness

agent = AgentHarness()

# 添加 MCP 服务器（自动连接）
info = await agent.add_mcp_server(
    "filesystem",
    command="mcp-server-filesystem",
    config={"args": ["/workspace"]}
)

# 查看已连接服务器
print(agent.list_connected_mcp_servers())

# 获取所有 MCP 工具
tools = agent.get_all_mcp_tools()
print(f"可用 MCP 工具: {[t.name for t in tools]}")
```

详见 [09-mcp-integration.md](./09-mcp-integration.md)。

### 技能方法

```python
def load_skills_from_dir(self, directory: Path) -> int:
    """从指定目录加载技能

    Args:
        directory: 包含技能文件的目录路径

    Returns:
        加载的技能数量
    """

def activate_skill(self, skill_name: str) -> bool:
    """激活指定技能

    激活的技能会在后续的 run() 调用中被注入到 system prompt。

    Args:
        skill_name: 技能名称

    Returns:
        True 如果激活成功，False 如果技能不存在
    """

def deactivate_skill(self, skill_name: str) -> bool:
    """停用指定技能

    Args:
        skill_name: 技能名称

    Returns:
        True 如果停用成功，False 如果技能未激活
    """

def get_matching_skills(self, user_input: str) -> list:
    """获取匹配用户输入的技能

    根据技能定义的 triggers（keywords/patterns）匹配用户输入。

    Args:
        user_input: 用户输入文本

    Returns:
        匹配的技能列表
    """

def list_skills(self) -> list[Skill]:
    """列出所有已加载完整内容的技能"""

def list_discovered_skills(self) -> list[SkillMetadata]:
    """列出所有已发现的技能元数据（Level 1）
    
    返回所有从技能目录发现的技能，包括尚未加载完整内容的。
    用于 UI 显示技能列表等场景。
    
    Returns:
        技能元数据列表
    """

def get_skill(self, name: str) -> Skill | None:
    """按名称获取技能
    
    Args:
        name: 技能名称
    
    Returns:
        技能实例，不存在则返回 None
    """
```

#### 技能自动注入

`AgentHarness.run()` 会自动将匹配的技能注入到 system prompt：

```python
from harness import AgentHarness

agent = AgentHarness(api_key="...")

# 技能自动匹配和注入
# 如果用户输入匹配某个技能的 triggers，该技能内容会被注入到 system prompt
result = await agent.run("将 README.md 转换为 Word 文档")

# 手动激活技能（即使不匹配 triggers 也会注入）
agent.activate_skill("code-review")
result = await agent.run("检查这段代码")
```

#### 完整示例

```python
from pathlib import Path
from harness import AgentHarness

agent = AgentHarness(api_key="...")

# 加载自定义技能目录
agent.load_skills_from_dir(Path(".harness/skills"))

# 查看匹配的技能
matching = agent.get_matching_skills("review this code")
print(f"匹配的技能: {[s.name for s in matching]}")

# 手动激活技能
agent.activate_skill("security-audit")

# 运行（技能会自动注入）
result = await agent.run("检查安全问题")

# 停用技能
agent.deactivate_skill("security-audit")
```

### 配置方法

```python
@classmethod
def from_config(cls, path: str) -> AgentHarness:
    """从 YAML 配置文件创建"""

@classmethod
def from_env(cls) -> AgentHarness:
    """从环境变量创建 AgentHarness

    支持的环境变量：
    - OPENAI_API_KEY / ANTHROPIC_API_KEY: API 密钥（优先 OPENAI_API_KEY）
    - HARNESS_MODEL: 模型名称（默认: gpt-4o）
    - HARNESS_PROVIDER: 提供商（openai/anthropic/auto）
    - HARNESS_BASE_URL: 自定义 API 端点（支持任意 OpenAI 兼容提供者）
    - HARNESS_LLM_EXTRA_HEADERS: 额外请求头（JSON 对象）
    - HARNESS_LLM_SESSION_ID: 会话标识（等价于 `x-opencode-session` 头）
    - HARNESS_MAX_ITERATIONS: 最大迭代次数
    - HARNESS_SYSTEM_PROMPT: 系统提示词
    - HARNESS_MEMORY_DIR: 记忆目录
    - HARNESS_SANDBOX_WORKSPACE: 沙箱工作区路径

    示例：
        ```python
        import os
        os.environ["OPENAI_API_KEY"] = "your-api-key"
        os.environ["HARNESS_BASE_URL"] = "https://api.your-provider.com/v1"
        os.environ["HARNESS_MODEL"] = "gpt-4o"
        # opencode zen/go 端点要求会话标识头（缺失返回 400 MissingSessionID）
        os.environ["HARNESS_LLM_SESSION_ID"] = "my-session"

        agent = AgentHarness.from_env()
        ```
    """
```

## HarnessConfig

```python
from harness.sdk.config import HarnessConfig

class HarnessConfig:
    # LLM 配置
    model: str = "gpt-4o"
    api_key: str | None = None
    provider: str = "auto"           # "anthropic", "openai", "auto" 自动检测（见下方说明）
    base_url: str | None = None      # 自定义 API 端点（本地 LLM、Azure 等）

    # 兼容性配置
    tool_result_role: str = "tool"   # 工具结果角色："tool" (原生) 或 "user" (兼容模式)

    # 上下文配置（新）
    context_window: int | str = "auto"  # "auto", "32k", "64k", "128k", "200k", 或 int
    max_tokens: int | str = "auto"       # 输出 token："auto" 或 int
    temperature: float = 1.0

    # 记忆配置
    memory_dir: str = ".harness/memory"
    session_window: int = 100        # 保留的消息数
    memory_md_path: Path | None = None  # 全局 MEMORY.md 文件路径

    # 工具配置
    sandbox_workspace: str | None = None
    enable_network: bool = False

    # Agent Loop 配置
    max_iterations: int = 10         # 最大迭代次数（业界标准：OpenAI Agents SDK: 10, LangChain: 10-15）
    tool_timeout: float = 30.0       # 默认单工具超时（秒）；Tool.timeout 可覆盖

    # 可选配置
    system_prompt: str = ""          # 为空则不发送系统提示
    extra_config: dict[str, Any] = field(default_factory=dict)

    # 文档大小检查
    max_document_size: int = 10 * 1024 * 1024  # 10MB, 单个文档解码后大小限制
    max_total_documents_size: int = 20 * 1024 * 1024  # 20MB, 所有文档总大小限制
    document_size_action: Literal["warn", "error", "truncate"] = "warn"  # 超限时的行为
    document_token_warning_ratio: float = 0.5  # 文档占用上下文窗口比例警告阈值

    # 安全配置
    security: SecurityConfig | None = None

    # 成本控制
    cost_control: CostControlConfig | None = None

    # 可观测性
    observability: ObservabilityConfig | None = None

    # 存储
    storage: StorageConfig | None = None

    # 输出卸载
    offload: OffloadConfig | None = None

    # 步骤预算控制（限制迭代和工具调用次数）
    step_budget: StepBudgetConfig | None = None

    # Guardrails（PII 检测和内容安全）
    guardrails: Any = None  # GuardrailConfig from harness.guardrails

    # 路由（CPU Router 成本优化）
    routing: RoutingConfig | None = None

    # 记忆评分（Retrieval Strength 和 Archive）
    memory_scoring: MemoryScoringConfig | None = None
```

> **注意**：`HarnessConfig` 没有提供以下虚构字段，传入会抛出 `TypeError`：
> `max_input_tokens`、`max_cost_per_run`、`max_tokens_per_run`、`vector_store`、
> `skill_dirs`、`sandbox_enabled`、`bash_timeout`、`bash_blacklist`、`model_presets`。
> 沙箱相关配置请使用 `SecurityConfig`（见下文），成本限制请使用 `CostControlConfig`。

### step_budget 步骤预算控制

使用 `StepBudgetConfig` 限制单次任务的迭代次数和工具调用次数，防止模型过度探索。

```python
from harness.sdk.config import HarnessConfig, StepBudgetConfig

config = HarnessConfig(
    max_iterations=3,  # 最大迭代次数
    step_budget=StepBudgetConfig(
        max_iterations_per_task=3,     # 任务最大迭代次数
        max_tool_calls_per_step=5,     # 单次 LLM 响应最大工具调用数
        max_tool_calls_per_task=10,    # 任务最大工具调用总数
        action_on_exceed="stop",        # 超限时的动作："stop" | "warn" | "throttle"
    ),
)

agent = AgentHarness(config=config, tools=[...])
```

#### 参数说明

| 参数 | 类型 | 默认值 | 说明 |
|-----|------|-------|------|
| `max_iterations_per_task` | int | 50 | 任务最大迭代次数 |
| `max_tool_calls_per_step` | int | 10 | 单次 LLM 响应最大工具调用数 |
| `max_tool_calls_per_task` | int | 200 | 任务最大工具调用总数 |
| `warning_threshold` | float | 0.8 | 触发警告的阈值比例 |
| `critical_threshold` | float | 0.95 | 触发严重警告的阈值比例 |
| `action_on_exceed` | str | "stop" | 超限时的动作："stop", "warn", "throttle" |

#### 推荐值

| 任务类型 | max_iterations | max_tool_calls_per_step | max_tool_calls_per_task |
|---------|----------------|------------------------|------------------------|
| 简单任务（读文件、回答问题） | 2-3 | 2-3 | 5 |
| 中等任务（代码分析、多步推理） | 5-7 | 5 | 10-15 |
| 复杂任务（代码生成、研究） | 10-15 | 10 | 50-100 |

### 文档大小检查

SDK 支持对上传的文档进行大小检查，防止过大的文档影响处理性能。

#### 配置参数

| 参数 | 类型 | 默认值 | 说明 |
|-----|------|-------|------|
| `max_document_size` | int | 10MB | 单个文档解码后大小限制 |
| `max_total_documents_size` | int | 20MB | 所有文档总大小限制 |
| `document_size_action` | str | "warn" | 超限时的行为：warn/error/truncate |
| `document_token_warning_ratio` | float | 0.5 | 文档占用上下文窗口比例警告阈值 |

#### 使用示例

```python
from harness import AgentHarness, HarnessConfig

# 配置文档大小检查
config = HarnessConfig(
    max_document_size=5 * 1024 * 1024,      # 5MB
    max_total_documents_size=10 * 1024 * 1024,  # 10MB
    document_size_action="error",           # 超限时抛出异常
)

agent = AgentHarness(config=config)

# 当文档超过限制时，会抛出 DocumentTooLargeError
try:
    result = await agent.run([
        {"type": "text", "text": "请分析这份文档"},
        {"type": "document", "source": {...}, "filename": "large.pdf"}
    ])
except DocumentTooLargeError as e:
    print(f"文档过大: {e.filename} ({e.size / 1024 / 1024:.1f}MB)")
```

#### 超限行为

| 行为 | 说明 |
|------|------|
| `warn` | 记录警告日志，继续处理 |
| `error` | 抛出 `DocumentTooLargeError` 异常 |
| `truncate` | 截断文档到限制大小 |

#### Token 使用警告

当文档解码后的估计 token 数超过上下文窗口的 50%（默认）时，SDK 会记录警告日志：

```
Documents may use ~100K tokens (50% of 200K context window), leaving limited space for response
```

### tool_result_role 兼容模式

Anthropic API 要求工具结果以特定格式发送：`role: "user"` + `tool_result` blocks。SDK 内部使用 `role: "tool"` 作为抽象，在发送到 API 前自动转换。

某些代理 API（如 OpenAI 格式的 proxy）不支持 `tool_result` blocks。使用 `tool_result_role="user"` 可将工具结果转换为普通用户消息。

#### 配置示例

```python
# 原生 Anthropic API（默认）- 使用 tool_result blocks
config = HarnessConfig(tool_result_role="tool")

# 兼容模式 - 适用于不支持 tool_result blocks 的 proxy API
config = HarnessConfig(
    tool_result_role="user",
    base_url="https://your-proxy-api.com/v1",
)

agent = AgentHarness(config=config)
```

#### 消息格式对比

**原生模式 (`tool_result_role="tool"`)**：
```python
{
    "role": "user",
    "content": [
        {
            "type": "tool_result",
            "tool_use_id": "toolu_123",
            "content": "文件内容..."
        }
    ]
}
```

**兼容模式 (`tool_result_role="user"`)**：
```python
{
    "role": "user",
    "content": "[TOOL RESULT - read_file]\nTool call ID: toolu_123...\nStatus: SUCCESS\n\n文件内容..."
}
```

兼容模式会包含工具名称和调用 ID，帮助模型识别这是哪个工具的返回结果。

#### 注意事项

- OpenAI provider 不需要此设置（直接使用 `role: "tool"`）
- 仅 Anthropic provider 需要配置此项
- 如果代理 API 支持 `tool_result` blocks，优先使用原生模式 (`tool_result_role="tool"`)

### 模型预设

`HarnessConfig` **没有** `model_presets` 字段。模型预设通过 `harness.model_presets` 模块
统一管理，并在 `provider="auto"` 时自动用于提供商检测和上下文窗口推断：

```python
from harness.model_presets import (
    MODEL_PRESETS,
    DEFAULT_PRESET,
    get_model_preset,
    parse_context_window,
    get_default_output_tokens,
)

preset = get_model_preset("gpt-4o")
print(preset.provider)              # "anthropic"
print(preset.context_window)        # 200000
print(get_default_output_tokens("gpt-4o"))  # 4096
```

### max_tokens 自动模式

当 `max_tokens = "auto"` 时（默认值），SDK 根据模型自动设置：

| 模型 | max_tokens |
|------|------------|
| claude-opus-4-6 | 8192 |
| gpt-4o | 8192 |
| gpt-4o-mini | 8192 |
| gpt-4o | 4096 |
| gpt-4o-mini | 4096 |
| 其他 | 4096 |

### 从 YAML 加载

```yaml
# harness.yaml
model: gpt-4o
max_iterations: 100
memory_dir: .harness/memory
context_window: auto        # "auto" / "32k" / "64k" / "128k" / "200k" / int
max_tokens: auto            # "auto" 或 int
temperature: 1.0
enable_network: false
# 安全配置（嵌套对象，而非 sandbox_enabled/bash_timeout/bash_blacklist）
security:
  enable_sandbox: true
  sandbox_blocked_commands:
    - "rm -rf /"
    - "sudo"
```

```python
agent = AgentHarness.from_config("harness.yaml")
```

## LLM 客户端

### LLMClient 接口

```python
from harness.llm.base import LLMClient, LLMResponse

class LLMClient(ABC):
    @property
    @abstractmethod
    def model_name(self) -> str:
        """模型名称"""

    @abstractmethod
    async def call(
        self,
        messages: list[dict[str, Any]],
        tools: list[ToolDefinition] | None = None,
        system: str | None = None,
        **kwargs,
    ) -> LLMResponse:
        """调用 LLM（额外的 provider 特定参数通过 **kwargs 传递）"""
```

### LLMResponse

```python
@dataclass
class LLMResponse:
    content: str                         # 文本内容
    tool_calls: list[ToolCall]           # 工具调用列表（ToolCall 对象）
    stop_reason: StopReason              # 停止原因（StopReason 枚举）
    usage: TokenUsage                    # token 使用统计
    raw_response: dict[str, Any] | None = None  # 原始响应
```

### TokenUsage

```python
@dataclass
class TokenUsage:
    input_tokens: int = 0               # 输入 token
    output_tokens: int = 0              # 输出 token
    cache_read_tokens: int = 0          # 缓存读取 token
    cache_write_tokens: int = 0         # 缓存写入 token
    tool_calls: int = 0                 # 工具调用次数

    # 计算属性
    @property
    def total_tokens(self) -> int:
        return self.input_tokens + self.output_tokens
```

### AnthropicClient

```python
from harness.llm.anthropic import AnthropicClient

client = AnthropicClient(
    api_key="sk-ant-...",
    model="gpt-4o",
)
```

### OpenAIClient

支持所有 OpenAI 兼容 API（DeepSeek、硅基流动、本地 vLLM 等）。

```python
from harness.llm.openai import OpenAIClient

client = OpenAIClient(
    api_key="sk-...",
    model="gpt-4o",
    base_url="https://api.openai.com/v1",  # 可自定义
)
```

#### 第三方 API 兼容性

OpenAIClient 已处理部分第三方 API 的非标准响应：

```python
# 自动处理非标准错误响应
# 某些 API 在错误时返回字符串而非标准响应对象
if isinstance(response, str):
    raise ValueError(f"API returned non-standard response: {response[:200]}")
```

**常见第三方 API**：

| 提供者 | base_url | 说明 |
|-------|----------|------|
| DeepSeek | `https://api.deepseek.com/v1` | ~0.01元/千token |
| 硅基流动 | `https://api.siliconflow.cn/v1` | 多模型支持 |
| 本地 vLLM | `http://localhost:8000/v1` | 本地推理 |
| 本地 Ollama | `http://localhost:11434/v1` | 本地推理 |

#### 多模态内容支持

OpenAIClient 支持发送多模态内容（文本 + 图片 + 文档）：

**Anthropic 格式**（推荐）：

```python
import base64

# 读取文档
with open("report.pdf", "rb") as f:
    pdf_data = base64.b64encode(f.read()).decode()

messages = [
    {
        "role": "user",
        "content": [
            {"type": "text", "text": "请分析这份文档"},
            {
                "type": "document",
                "source": {
                    "type": "base64",
                    "media_type": "application/pdf",
                    "data": pdf_data
                },
                "filename": "report.pdf"
            }
        ]
    }
]

result = await agent.run(messages)
```

**自动降级机制**：

当使用不支持 `file` 类型的 OpenAI 兼容 API（如 GLM、Qwen、本地模型）时，SDK 会自动检测错误并重试，将文档内容解码后作为文本嵌入消息：

```python
# 自动降级流程：
# 1. 发送包含文档的多模态消息
# 2. API 返回 "content type file not supported" 错误
# 3. SDK 自动解码 base64 文档内容
# 4. 转换为文本块嵌入消息：
#    "\n\n--- Attached File: report.pdf ---\n{文档内容}\n--- End of File ---\n"
# 5. 重试 API 调用
```

**支持的第三方 API 文档处理**：

| API | 文档支持方式 | 说明 |
|-----|------------|------|
| OpenAI 官方 | ✅ 原生支持 | 使用 `file` 类型 |
| GLM (智谱) | ✅ 自动降级 | 文档转文本嵌入 |
| Qwen (通义) | ✅ 自动降级 | 文档转文本嵌入 |
| 本地 vLLM | ✅ 自动降级 | 文档转文本嵌入 |
| 本地 Ollama | ✅ 自动降级 | 文档转文本嵌入 |

**注意事项**：

- 图片内容在降级模式下会显示为 `[Image attached: image/png]` 占位符
- 文档内容会被完整解码并嵌入消息，确保模型能理解
- 自动降级仅在 API 返回不支持错误时触发，不影响支持 `file` 类型的 API

#### 参数说明

| 参数 | 类型 | 默认值 | 说明 |
|-----|------|-------|------|
| `api_key` | str | 必填 | API Key |
| `model` | str | 必填 | 模型名称 |
| `base_url` | str | OpenAI URL | API 基础 URL |
| `max_tokens` | int | 8192 | 最大输出 token |
| `temperature` | float | 1.0 | 生成温度 |
| `timeout` | float | 120.0 | 请求超时（秒） |

### 自定义 LLM 客户端

```python
from harness.llm.base import LLMClient, LLMResponse
from harness import AgentHarness

class MyLLM(LLMClient):
    @property
    def model_name(self) -> str:
        return "my-model"

    async def call(self, messages, tools=None, system=None, **kwargs) -> LLMResponse:
        # 实现自定义 LLM 调用逻辑
        ...

# 直接传入
agent = AgentHarness(llm_client=MyLLM())
```

## CPU Router（成本优化的 LLM 路由）

CPU Router 使用轻量级 CPU 模型（如 Qwen2.5-1.5B）作为路由器，根据请求复杂度路由到不同的下游模型，实现成本优化。

### 架构

```
User Request → Router (CPU) → high/low label → Downstream LLM
```

### RoutingConfig

```python
from harness.sdk.config import RoutingConfig

class RoutingConfig:
    # 下游模型配置（高性能模型）
    high_model: str = ""              # 模型名称
    high_provider: str = "auto"       # "auto" 自动检测
    high_api_key: str | None = None   # 可选，覆盖全局 api_key
    high_base_url: str | None = None  # 可选，覆盖全局 base_url
    high_description: str = "高级模型，适合复杂任务"

    # 下游模型配置（低成本模型）
    low_model: str = ""
    low_provider: str = "auto"
    low_api_key: str | None = None
    low_base_url: str | None = None
    low_description: str = "基础模型，适合简单任务"

    # 路由器配置（二选一）
    router_model_path: str | None = None  # 嵌入式：GGUF 文件路径
    router_url: str | None = None         # HTTP：llama-server URL
    router_context_window: int | str = "auto"  # 上下文大小

    # 路由行为
    default_route: Literal["high", "low"] = "high"  # 路由失败时的默认路由
    router_timeout: float = 0.2                     # 路由超时（秒）
    history_window: int = 5                         # 考虑的历史消息数

    # 自定义路由 prompt
    route_prompt_template: str | None = None
```

### 使用示例

#### 基础配置

```python
from harness import AgentHarness
from harness.sdk.config import RoutingConfig

agent = AgentHarness(
    routing=RoutingConfig(
        high_model="gpt-4o",
        low_model="gpt-4o-mini",
        router_model_path="models/qwen2.5-1.5b.gguf",
    ),
    tools=[ReadTool()],
)
```

#### 自动检测 provider

```python
# provider 自动检测（复用 model_presets.py）
routing = RoutingConfig(
    high_model="gpt-4o",  # 自动检测 → anthropic
    low_model="qwen-plus",           # 自动检测 → openai
    router_model_path="models/qwen3.5-0.8b.gguf",
)
```

#### 不同服务商

```python
routing = RoutingConfig(
    high_model="gpt-4o",
    high_api_key="sk-openai-xxx",
    low_model="deepseek-chat",
    low_api_key="sk-deepseek-xxx",
    low_base_url="https://api.deepseek.com/v1",
    router_model_path="models/qwen3.5-0.8b.gguf",
)
```

### EmbeddedLlamaClient

嵌入式 Llama 客户端，使用 llama-cpp-python 加载 GGUF 模型。

```python
from harness.llm.llama_cpp import EmbeddedLlamaClient

client = EmbeddedLlamaClient(
    model_path="models/qwen2.5-1.5b-instruct-q4_k_m.gguf",
    context_window="auto",  # 从文件名推断
    n_gpu_layers=0,         # 0 = CPU only
)
```

#### context_window 自动推断

从 GGUF 文件名推断模型名称并设置上下文大小：

| 文件名 | 推断模型名 | 默认 context_window |
|--------|-----------|-------------------|
| `qwen3.5-0.8b-instruct-q4_k_m.gguf` | `qwen3.5-0.8b` | 2048（路由任务足够） |
| `qwen2.5-1.5b-chat-q5_k_m.gguf` | `qwen2.5-1.5b` | 2048 |

未知模型默认使用 2048，足够路由任务使用。

### RoutingLLMClient

路由 LLM 客户端，实现请求路由逻辑。

```python
from harness.llm.routing import RoutingLLMClient
from harness.sdk.config import RoutingConfig

config = RoutingConfig(
    high_model="gpt-4o",
    low_model="gpt-4o-mini",
    router_model_path="models/qwen2.5-1.5b.gguf",
)

client = RoutingLLMClient(
    config=config,
    high_client=OpenAIClient(model="gpt-4o"),
    low_client=OpenAIClient(model="gpt-4o-mini"),
)

response = await client.call(messages)
```

### 路由判断逻辑

默认路由判断标准：

| 判断条件 | 路由目标 |
|---------|---------|
| 需要多步推理 | high |
| 需要调用多个工具 | high |
| 需要代码生成或修改 | high |
| 需要深度分析或报告 | high |
| 简单问答、查询、翻译 | low |

**重要**：当不确定时，选择 high。宁可浪费也不要牺牲质量。

### 进度事件

路由决策会触发 `ProgressEventType.ROUTER_DECISION` 事件：

```python
from harness import AgentHarness, ProgressEvent, ProgressEventType

def on_progress(event: ProgressEvent):
    if event.type == ProgressEventType.ROUTER_DECISION:
        print(f"路由到: {event.data['route']}")
        print(f"目标模型: {event.data['target_model']}")
        print(f"路由延迟: {event.data['router_latency_ms']:.1f}ms")

agent = AgentHarness(routing=routing)
result = await agent.run("帮我分析这段代码", on_progress=on_progress)
```

### 依赖安装

```bash
# 安装 llama-cpp-python（嵌入式模式）
pip install llama-cpp-python

# 或安装预编译版本（推荐）
# macOS (Apple Silicon)
CMAKE_ARGS="-DLLAMA_METAL=on" pip install llama-cpp-python

# Linux (CUDA)
CMAKE_ARGS="-DLLAMA_CUBLAS=on" pip install llama-cpp-python
```

## UpdateCoreMemoryTool

`UpdateCoreMemoryTool` 允许 Agent 将用户偏好、项目约定和重要决策持久化到长期记忆（MEMORY.md）。

### 基本信息

| 属性 | 值 |
|------|-----|
| 工具名称 | `update_core_memory` |
| 描述 | 更新用户偏好或项目约定到长期记忆 |
| 导入 | `from harness import UpdateCoreMemoryTool` |

### 输入 Schema

```python
{
    "type": "object",
    "properties": {
        "category": {
            "type": "string",
            "enum": [
                "user_profile",      # 用户偏好
                "key_decisions",     # 关键决策
                "learned_patterns",  # 学习到的模式
                "project_context",   # 项目上下文
            ],
            "description": "记忆类别",
        },
        "content": {
            "type": "string",
            "description": "记忆内容",
        },
        "action": {
            "type": "string",
            "enum": ["add", "remove"],
            "description": "操作类型",
        },
    },
    "required": ["category", "content", "action"],
}
```

### 使用示例

```python
from harness import AgentHarness, UpdateCoreMemoryTool

agent = AgentHarness(
    tools=[UpdateCoreMemoryTool()],
)

# Agent 会自动在适当时机调用工具存储记忆
# 例如用户说「我习惯用深色主题」
# → category=user_profile, content="主题偏好：深色"

# 用户说「以后回复简短一点」
# → category=learned_patterns, content="回复风格：简洁"
```

### 重要规则

1. **提炼内容**：不要存储用户原话，要提炼成简洁的陈述
   - 用户说「使用 cmd，不要用 powershell」 → 存储「Shell：使用 cmd（不使用 PowerShell）」
2. **避免重复**：添加前先检查是否已有类似记忆，如有则不要重复添加
3. **适用场景**：用户提到长期偏好、工作环境、项目约束等

下一步 → [内置工具](#内置工具) | [权限系统](#权限系统)

---

## PermissionSet

`PermissionSet` 定义工具执行的权限控制，管理路径、命令和网络访问权限。

### 基本信息

| 属性 | 值 |
|------|-----|
| 导入 | `from harness import PermissionSet` |

### 字段

```python
@dataclass
class PermissionSet:
    # 路径权限
    allowed_read_paths: set[Path]     # 允许读取的路径
    allowed_write_paths: set[Path]    # 允许写入的路径

    # 命令权限
    allowed_commands: set[str]        # 允许执行的命令
    blocked_commands: set[str]        # 禁止执行的命令

    # 网络权限
    allowed_hosts: set[str]           # 允许访问的主机
    network_enabled: bool = False     # 是否启用网络
```

### 工厂方法

| 方法 | 说明 | 返回值 |
|------|------|--------|
| `full_access()` | 完全访问权限 | 启用网络，所有路径和命令可访问 |
| `read_only(paths)` | 只读权限 | 指定路径可读，不可写 |
| `sandbox(workspace, allow_network)` | 沙箱权限 | 工作目录可读写，系统临时目录可读写 |

### 检查方法

| 方法 | 参数 | 返回值 | 说明 |
|------|------|--------|------|
| `is_path_allowed(path, mode)` | path: 路径, mode: "read"/"write" | bool | 检查路径是否可访问 |
| `is_command_allowed(command)` | command: 命令 | bool | 检查命令是否允许执行 |
| `is_host_allowed(host)` | host: 主机名 | bool | 检查主机是否可访问 |
| `merge(other)` | other: PermissionSet | PermissionSet | 合并两个权限集 |

### 使用示例

```python
from harness import PermissionSet

# 沙箱模式：仅允许访问工作目录
permissions = PermissionSet.sandbox(
    workspace="/workspace",
    allow_network=False,
)

# 完全访问
permissions = PermissionSet.full_access()

# 只读模式
permissions = PermissionSet.read_only(
    paths=["/workspace", "/data"]
)

# 合并权限
combined = permissions.merge(PermissionSet(
    allowed_hosts={"api.example.com"},
    network_enabled=True,
))
```

下一步 → [流式处理](#流式处理) | [浏览器工具](#浏览器工具)

---

## Streaming

`Streaming` 模块提供流式输出处理，支持缓冲区管理和背压控制。

### 基本信息

| 导入 | `from harness import StreamingConfig, StreamingHandler, StreamingStats` |

### StreamingConfig

```python
@dataclass
class StreamingConfig:
    buffer_size: int = 8192              # 缓冲区最大块数
    backpressure_threshold: float = 0.9  # 背压触发阈值（90% 容量）
    pause_on_backpressure: bool = True   # 背压时暂停上游
    max_pause_duration: float = 5.0      # 最大暂停时长（秒）
```

### StreamingStats

```python
@dataclass
class StreamingStats:
    chunks_received: int = 0         # 接收的块数
    chunks_processed: int = 0        # 处理的块数
    backpressure_events: int = 0     # 背压事件次数
    total_pause_time: float = 0.0    # 总暂停时间
    buffer_high_watermark: int = 0   # 缓冲区高水位

    @property
    def is_healthy(self) -> bool:
        """检查流是否健康（无过多背压）"""
        return self.backpressure_events < 10
```

### StreamingHandler

```python
handler = StreamingHandler(
    config=StreamingConfig(buffer_size=4096),
    on_progress=my_callback,
    on_chunk=my_chunk_handler,
)

# 使用示例
async for chunk in llm.stream(messages):
    await handler.handle(chunk)
    if handler.should_pause:
        await asyncio.sleep(0.1)

content = handler.get_full_content()
tool_calls = handler.get_tool_calls()
```

### 属性

| 属性 | 类型 | 说明 |
|------|------|------|
| `buffer_size` | int | 当前缓冲区大小 |
| `buffer_usage` | float | 缓冲区使用率 (0.0-1.0) |
| `should_pause` | bool | 是否应暂停上游 |
| `stats` | StreamingStats | 流式统计信息 |

### 方法

| 方法 | 说明 |
|------|------|
| `handle(chunk)` | 处理传入的块 |
| `get_full_content()` | 获取累积的文本内容 |
| `get_tool_calls()` | 获取累积的工具调用 |
| `clear()` | 清空缓冲区和累积内容 |

下一步 → [浏览器工具](#浏览器工具) | [权限系统](#权限系统)

---

## Browser Tools

`Browser Tools` 提供基于 Playwright 的浏览器自动化功能，适用于需要精确控制的场景（如金融/银行操作）。

### 基本信息

| 导入 | `from harness import BrowserManager, get_browser_tools, BrowserNavigateTool, BrowserClickTool, BrowserTypeTool, BrowserExtractTool, BrowserScreenshotTool, BrowserWaitTool, BrowserCloseTool` |

### 安装依赖

```bash
pip install harness-sdk[browser]
# 或
pip install playwright && playwright install
```

### BrowserManager（单例）

`BrowserManager` 管理 Playwright 浏览器实例的生命周期。

```python
from harness import BrowserManager

# 获取页面（自动启动浏览器）
page = await BrowserManager.get_page()

# 配置浏览器
BrowserManager.configure(
    headless=True,              # 无头模式
    browser_type="chromium",    # 浏览器类型
    default_timeout=30000,      # 默认超时（毫秒）
    auto_screenshot=True,       # 自动截图
)

# 使用系统浏览器（无需下载）
BrowserManager.use_system_browser()

# 关闭浏览器
await BrowserManager.close()
```

### 浏览器类型

| 类型 | 说明 | 依赖 |
|------|------|------|
| `chromium` | Playwright 内置 Chromium | 需要 `playwright install` |
| `firefox` | Playwright 内置 Firefox | 需要 `playwright install` |
| `webkit` | Playwright 内置 WebKit | 需要 `playwright install` |
| `msedge` | 系统 Microsoft Edge | 无需下载，适合内网环境 |
| `chrome` | 系统 Google Chrome | 无需下载 |

### 工具列表

| 工具 | 名称 | 说明 |
|------|------|------|
| `BrowserNavigateTool` | `browser_navigate` | 导航到 URL，等待页面加载 |
| `BrowserClickTool` | `browser_click` | 点击元素，自动等待元素可见 |
| `BrowserTypeTool` | `browser_type` | 在输入框中输入文本 |
| `BrowserExtractTool` | `browser_extract` | 从页面提取文本或数据 |
| `BrowserScreenshotTool` | `browser_screenshot` | 截图（全页面或特定元素） |
| `BrowserWaitTool` | `browser_wait` | 等待条件（元素、URL、超时） |
| `BrowserCloseTool` | `browser_close` | 关闭浏览器，释放资源 |

### 工厂函数

```python
from harness import get_browser_tools

# 获取所有浏览器工具
tools = get_browser_tools()

# 使用
agent = AgentHarness(tools=tools)
```

### 使用示例

```python
from harness import AgentHarness, get_browser_tools

agent = AgentHarness(tools=get_browser_tools())

# Agent 会自动使用浏览器工具完成任务
result = await agent.run("访问 example.com 并提取页面标题")
```

下一步 → [类型定义](#类型定义) | [UpdateCoreMemoryTool](#updatecorememorytool)

---

## 类型定义

### MessageRole

```python
class MessageRole(Enum):
    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"
    TOOL = "tool"
```

### LoopState

Agent 循环状态机（`harness.types.LoopState`）：

```python
class LoopState(Enum):
    IDLE = "idle"                   # 空闲，等待输入
    BUILDING_CONTEXT = "building"  # 构建上下文
    CALLING_LLM = "calling"        # 调用 LLM
    PARSING_RESPONSE = "parsing"   # 解析响应
    EXECUTING_TOOLS = "executing"  # 执行工具
    COMPLETED = "completed"        # 完成
    ERROR = "error"                # 错误状态
    INTERRUPTED = "interrupted"    # 被中断
    STUCK = "stuck"                # 陷入停滞
```

### LoopResult

```python
@dataclass
class LoopResult:
    status: LoopState                       # 最终状态（LoopState 值）
    session: Session                        # 会话对象
    messages: list[Message] = field(default_factory=list)  # 消息列表
    final_response: str | None = None       # 最终文本内容
    iterations: int = 0                     # 实际循环次数
    error: str | None = None                # 错误信息
    token_usage: TokenUsage = field(default_factory=TokenUsage)  # token 使用统计

    # 计算属性
    @property
    def content(self) -> str:
        return self.final_response or ""    # 最终响应内容
```

### StreamEvent

流式输出事件（`harness.types.StreamEvent`），对齐业界实践 (LangGraph/CrewAI/OpenAI SDK)：

```python
@dataclass
class StreamEvent:
    type: str       # "text" | "tool_calls" | "done" | "error" | "goal_*"
    text: str = ""  # 文本块内容 (type="text")
    tool_calls: list[ToolCall] = field(default_factory=list)
    usage: TokenUsage = field(default_factory=TokenUsage)
    error: str | None = None

    # 结构化信封 (industry convention)
    source: str = "agent"   # 事件来源: "agent" | "goal_loop" | "tool" | "system"
    category: str = "text"  # 关注点分离: "text" | "lifecycle" | "tool" | "verification"
    seq: int = 0            # 严格递增序列号
    event_id: str = ""      # 唯一事件 ID
    parent_id: str | None = None  # 父事件 ID (因果链追溯)

    # 目标驱动字段
    iteration: int | None = None
    achieved: bool | None = None
    goal_result: Any = None
```

#### 事件来源 (source)

| source | 说明 |
|--------|------|
| `"agent"` | Agent 执行产生 (文本块、工具调用) |
| `"goal_loop"` | GoalLoop 产生 (迭代、验证、目标完成) |
| `"tool"` | 工具执行产生 |
| `"system"` | 系统事件 |

#### 事件分类 (category)

| category | 说明 |
|----------|------|
| `"text"` | 文本输出 |
| `"lifecycle"` | 生命周期事件 (goal_start, goal_iteration, goal_done) |
| `"tool"` | 工具执行事件 |
| `"verification"` | 验证事件 (goal_verification) |

#### 使用示例

```python
from harness import AgentHarness

agent = AgentHarness()

# 基础流式
async for event in agent.stream("写一篇短文"):
    if event.type == "text":
        print(event.text, end="")
    elif event.type == "done":
        print(f"\n耗时: {event.usage.total_tokens} tokens")

# 目标驱动流式
async for event in agent.stream_goal("修复所有类型错误"):
    if event.type == "text":
        print(event.text, end="")
    elif event.type == "goal_iteration":
        print(f"第 {event.iteration} 轮迭代完成")
    elif event.type == "goal_verification":
        status = "达成" if event.achieved else "未达成"
        print(f"验证: {status}")
    elif event.type == "goal_done":
        result = event.goal_result
        print(f"目标完成: {result.status.value}")
```

### ToolCall

LLM 返回的工具调用（`harness.types.ToolCall`，注意没有独立的 `ToolCallRecord`）：

```python
@dataclass
class ToolCall:
    id: str                 # 工具调用 ID
    name: str               # 工具名称
    arguments: dict[str, Any]  # 调用参数
```

### GoalStatus

```python
from harness.loop import GoalStatus

class GoalStatus(Enum):
    ACHIEVED = "achieved"               # 目标达成
    TIMEOUT = "timeout"                 # 超时
    MAX_ITERATIONS = "max_iterations"   # 达到最大迭代
    MAX_RESETS = "max_resets"           # 达到最大重置次数
    ERROR = "error"                     # Agent 执行错误
    VERIFIER_FAULT = "verifier_fault"   # 验证器故障
    CANCELLED = "cancelled"             # 用户取消
```

### GoalConfig

```python
from harness.loop import GoalConfig

@dataclass
class GoalConfig:
    description: str                    # 目标描述
    session_id: str | None = None       # 会话 ID（用于对话连续性）
    success_criteria: str | None = None # 成功标准
    workspace_dir: str = "."            # 工作目录
    max_iterations: int = 50            # 最大迭代次数
    max_context_resets: int = 5         # 最大上下文重置次数
    timeout_seconds: int = 3600         # 超时时间（秒）
    verification_method: VerificationMethod = VerificationMethod.LLM  # 验证方法
    custom_verifier: Callable | None = None  # 自定义验证函数
    tool_verification_config: ToolVerificationConfig | None = None  # 工具验证配置
    max_tokens: int | None = None       # 最大 token 数
    max_cost_usd: float | None = None   # 最大成本（美元）
```

### VerificationMethod

```python
from harness.loop import VerificationMethod

class VerificationMethod(Enum):
    LLM = "llm"         # LLM 验证（默认）
    CUSTOM = "custom"   # 自定义验证函数
    TOOL = "tool"       # 工具验证（pytest/mypy/ruff/gradle 等）
```

| 验证方法 | 说明 | 使用场景 |
|---------|------|---------|
| `LLM` | 让 LLM 判断目标是否达成 | 主观目标、文档生成、分析任务 |
| `CUSTOM` | 用户提供的验证函数 | 自定义逻辑、外部系统检查 |
| `TOOL` | 运行测试/Lint/类型检查 | 代码修复、测试覆盖率、重构验证 |

**工具验证示例**：

```python
from harness.loop import GoalConfig, VerificationMethod
from harness.loop.tool_verification import ToolVerificationConfig

config = GoalConfig(
    description="修复所有类型错误",
    verification_method=VerificationMethod.TOOL,
    tool_verification_config=ToolVerificationConfig.python_defaults(),
)
```

详见 [10-loop-engineering.md](./10-loop-engineering.md) 的工具验证章节。

### GoalResult

```python
from harness.loop import GoalResult

@dataclass
class GoalResult:
    goal: str                           # 目标描述
    status: GoalStatus                  # 执行状态
    total_iterations: int               # 总迭代次数
    context_resets: int                 # 上下文重置次数
    total_tokens: TokenUsage            # Token 使用量
    duration_seconds: float             # 执行时长
    final_response: str                 # 最终响应
    verification_log: list[VerificationRecord]  # 验证日志
    error: str | None = None            # 错误详情
```

详见 [10-loop-engineering.md](./10-loop-engineering.md)。

## Automation API

Automation 是 Loop Engineering Phase 2 的核心 API，整合 Trigger + GoalConfig 实现自动化执行。

### Automation

```python
from harness.loop import Automation, AutomationStatus

# 创建定时任务
automation = Automation(
    name="daily-report",
    schedule="0 9 * * *",           # cron 表达式：每天 9:00
    goal="生成每日报告并发送到 Slack",
    skills=["report-generation"],
)

# 创建间隔任务
health_check = Automation(
    name="health-check",
    interval_seconds=300,           # 每 5 分钟
    goal="检查系统健康状态",
)

# 启动
await automation.start(agent)

# 查看状态
print(f"状态: {automation.status}")  # RUNNING

# 停止
await automation.stop()
```

### AutomationConfig

```python
from harness.loop import AutomationConfig

@dataclass
class AutomationConfig:
    name: str                              # 自动化名称
    goal: str                              # 目标描述

    # 触发方式（三选一）
    schedule: str | None = None            # cron 表达式
    interval_seconds: int | None = None    # 间隔秒数
    trigger: Trigger | None = None         # 自定义 Trigger

    # Goal 配置
    workspace_dir: str = "."
    max_iterations: int = 50
    timeout_seconds: int = 3600
    custom_verifier: Callable | None = None

    # 输出配置
    skills: list[str] = field(default_factory=list)
```

### AutomationStatus

```python
class AutomationStatus(Enum):
    PENDING = "pending"     # 等待启动
    RUNNING = "running"     # 运行中
    PAUSED = "paused"       # 已暂停
    STOPPED = "stopped"     # 已停止
    ERROR = "error"         # 错误状态
```

### AutomationResult

```python
@dataclass
class AutomationResult:
    automation_name: str
    status: AutomationStatus
    goal_result: GoalResult | None = None
    last_run: datetime | None = None
    run_count: int = 0
    error_count: int = 0
    error_message: str | None = None
```

详见 [06-trigger-system.md](./06-trigger-system.md)。

## Trigger System API

Trigger System 提供触发器基础设施，支持时间、事件驱动的自动化执行。

### CronTrigger

```python
from harness.triggers import CronTrigger, TriggerAction

trigger = CronTrigger(
    schedule="0 9 * * *",  # 每天 9:00
    action=TriggerAction(
        goal="生成每日报告",
        skills=["report-generation"],
    ),
    timezone="Asia/Shanghai",
    jitter_seconds=60,     # 添加随机延迟避免同时触发
)

# 查看下次运行时间
next_runs = trigger.get_next_runs(5)
for run_time in next_runs:
    print(f"下次运行: {run_time}")

# 启动
await trigger.start(callback=my_callback)

# 停止
await trigger.stop()
```

### IntervalTrigger

```python
from harness.triggers import IntervalTrigger

trigger = IntervalTrigger(
    interval_seconds=300,  # 每 5 分钟
    action=TriggerAction(
        goal="检查系统健康状态",
    ),
    start_immediately=False,  # 是否立即触发第一次
)

# 最小间隔为 1 秒
# trigger = IntervalTrigger(interval_seconds=0.1)  # ValueError!
```

### TriggerAction

```python
from harness.triggers import TriggerAction, TriggerEvent

action = TriggerAction(
    goal="修复所有类型错误",           # 目标描述
    workspace_dir=".",                # 工作目录
    max_iterations=50,                # 最大迭代
    timeout_seconds=3600,             # 超时时间
    custom_verifier=None,             # 自定义验证器
    skills=["typescript"],            # 激活的技能
)

# 转换为 GoalConfig
event = TriggerEvent(trigger_type=TriggerType.CRON, trigger_id="trigger-1")
goal_config = action.to_goal_config(event)
```

### TriggerManager

```python
from harness.triggers import TriggerManager, TriggerType
from harness import AgentHarness

agent = AgentHarness()
manager = TriggerManager(agent)

# 注册触发器
trigger_id = manager.register(
    trigger=CronTrigger(schedule="0 9 * * *", action=action),
    enabled=True,
)

# 列出所有触发器
triggers = manager.list_triggers()
for t in triggers:
    print(f"ID: {t['id']}, Type: {t['type']}, Enabled: {t['enabled']}")

# 启动所有触发器
await manager.start()

# 停止所有触发器
await manager.stop()

# 注销触发器
manager.unregister(trigger_id)
```

### TriggerType & TriggerState

```python
from harness.triggers import TriggerType, TriggerState

class TriggerType(Enum):
    CRON = "cron"           # 定时触发
    INTERVAL = "interval"   # 间隔触发
    WEBHOOK = "webhook"     # HTTP webhook
    HEARTBEAT = "heartbeat" # 心跳
    FILE_WATCH = "file_watch"  # 文件变化
    EVENT = "event"         # 事件总线

class TriggerState(Enum):
    IDLE = "idle"           # 空闲
    RUNNING = "running"     # 运行中
    PAUSED = "paused"       # 已暂停
    STOPPED = "stopped"     # 已停止
    ERROR = "error"         # 错误
```

详见 [06-trigger-system.md](./06-trigger-system.md)。

## Service 模块 (Spring Cloud 集成)

`harness.service` 模块提供 FastAPI 服务包装，用于 Spring Cloud 微服务集成。

### 安装

```bash
# 基础服务
pip install harness-sdk[service]

# Prometheus 指标
pip install harness-sdk[prometheus]

# Redis 分布式存储
pip install harness-sdk[redis]

# Nacos 服务发现
pip install harness-sdk[nacos]
```

### 快速启动

```python
from harness.service import app

# 使用 uvicorn 运行
# uvicorn harness.service:app --port 8000
```

### FastAPI 应用

```python
from harness.service import app

# 可用端点：
# GET  /health              - 健康检查
# GET  /metrics             - Prometheus 指标
# POST /api/run             - 同步执行 Agent
# GET  /api/sessions/{id}   - 获取会话
# DELETE /api/sessions/{id} - 清除会话
# WebSocket /ws/run         - 流式执行
```

### TracingMiddleware

从 Spring Cloud Gateway 提取 W3C TraceContext：

```python
from harness.service import TracingMiddleware
from fastapi import FastAPI

app = FastAPI()
app.add_middleware(TracingMiddleware)
```

**支持的 Header 格式**：
- `traceparent` (W3C TraceContext)
- `X-B3-TraceId` (Zipkin/Sleuth)
- `X-Trace-Id` (自定义)

### MetricsCollector

Prometheus 指标收集器：

```python
from harness.service.metrics import MetricsCollector, MetricsConfig, get_metrics_collector

# 使用全局收集器
collector = get_metrics_collector()
collector.setup()

# 记录指标
collector.record_iteration()
collector.record_tool_call("bash", success=True, duration_seconds=0.5)
collector.record_token_usage(usage)

# 导出 Prometheus 格式
metrics_data = collector.export()
```

**导出的指标**：

| 指标名 | 类型 | 说明 |
|-------|------|------|
| `harness_loop_iterations_total` | Counter | 总循环迭代次数 |
| `harness_tool_calls_total` | Counter | 工具调用次数 |
| `harness_llm_tokens_total` | Counter | Token 使用量 |
| `harness_session_duration_seconds` | Histogram | 会话持续时间 |
| `harness_active_sessions` | Gauge | 当前活跃会话数 |

### RedisSessionStore

分布式会话存储：

```python
from harness.service.store_redis import RedisSessionStore, RedisSessionConfig

# 创建存储
store = RedisSessionStore("redis://localhost:6379")

# 或使用配置对象
config = RedisSessionConfig(
    redis_url="redis://localhost:6379",
    key_prefix="harness:session",
    ttl_seconds=3600,
)
store = RedisSessionStore(config=config)

# 操作
await store.save(session)
session = await store.load("session-123")
await store.delete("session-123")
```

**特点**：
- JSON 序列化（非 pickle），跨语言兼容
- Schema 版本管理
- TTL 自动清理

### RedisDistributedLock

分布式锁：

```python
from harness.service.store_redis import RedisDistributedLock

lock = RedisDistributedLock("redis://localhost:6379")

# 获取锁
token = await lock.acquire("my-resource", timeout=30)
if token:
    try:
        # 执行需要锁保护的操作
        pass
    finally:
        await lock.release("my-resource", token)
```

### 服务发现

```python
from harness.service.discovery import (
    NacosServiceRegistry,
    EurekaServiceRegistry,
    ServiceInstance,
    get_service_instance,
    get_pod_ip,
)

# 创建服务实例（自动检测 IP）
instance = get_service_instance("harness-agent", 8000)

# Nacos 注册
registry = NacosServiceRegistry("nacos:8848")
await registry.register(instance)
await registry.deregister(instance)

# Eureka 注册
registry = EurekaServiceRegistry("http://eureka:8761")
await registry.register(instance)
```

### 错误处理

统一错误响应格式：

```python
from harness.service.error_handler import ErrorCode, create_error_response

# 创建错误响应
error = create_error_response(
    ErrorCode.INVALID_INPUT,
    "Invalid parameter value",
    trace_id="abc123",
)

# 返回 JSON
# {
#     "errorCode": "AGENT_400_001",
#     "errorMessage": "Invalid parameter value",
#     "traceId": "abc123",
#     "timestamp": "2026-06-16T10:00:00Z"
# }
```

**错误码定义**：

| 错误码 | HTTP 状态 | 说明 |
|-------|----------|------|
| `AGENT_400_001` | 400 | 输入参数无效 |
| `AGENT_401_001` | 401 | 未授权 |
| `AGENT_403_001` | 403 | 禁止访问 |
| `AGENT_404_001` | 404 | 资源不存在 |
| `AGENT_500_001` | 500 | 内部错误 |
| `AGENT_502_001` | 502 | LLM 服务错误 |
| `AGENT_502_002` | 502 | 工具执行错误 |
| `AGENT_400_002` | 400 | 预算超限 |
| `AGENT_400_003` | 400 | 迭代次数超限 |
| `AGENT_400_004` | 400 | 检测到死循环 |

### 可选依赖状态

运行时检测可选依赖是否可用：

```python
from harness.service import (
    PROMETHEUS_AVAILABLE,  # prometheus-client
    REDIS_AVAILABLE,       # redis
)
from harness.service.discovery import (
    NACOS_AVAILABLE,       # nacos-sdk-python
    EUREKA_AVAILABLE,      # 始终 True (HTTP API)
)
```

## 确定性闸门 / 共享状态 / 人工兜底 API

> 设计详见 [13-orchestrator.md](./13-orchestrator.md#确定性闸门抽象层deterministic-gate-abstraction)。`strict=True` 时自动装配；默认关闭，存量零迁移。

### DeterministicGate

```python
from harness.gate import DeterministicGate, FormatValidator, FactGrounder, LogicReconciler
from harness.gate.reconciliation import Reconciler
from harness.gate.models import GateVerdict

gate = DeterministicGate(
    validators=[FormatValidator(output_model=Report),
                FactGrounder(),
                LogicReconciler(rules=[...])],
    reconciler=Reconciler(),
)
verdict: GateVerdict = gate.check(content, sources=<工具记录/调用时sources=)
# verdict.passed / verdict.findings / verdict.delivered_content
```

- 三维校验（格式/事实/逻辑）100% 代码裁决；`FactGrounder` 双通道可信源（工具溯源 ∪ `sources=`），冲突以 `sources=` 优先，并集为空 → 标存疑/拦截。
- 交付前对账：结论 ↔ 可信源字段反向核对。

### SharedStateStore

```python
from harness.state import SharedStateStore, MemoryBackend, FileBackend, RedisBackend, DBBackend

store = SharedStateStore(backend=FileBackend(path=".worktree/state.db"))
await store.put(BlackboardItem(type="decision", content=..., source_agent="planner",
                                confidence=0.9, base_version=0))
await store.write_if_version("id", new_content, base_version=1)   # CAS 乐观并发
```

- 后端：`memory`(测试) / `file`(worktree，开发) / `redis` / `db`(生产，optional extras)。
- 写分层 additive/authoritative；冲突集显性化，禁静默覆写。
- `read_verifier_raise=True`（`strict` 下）对伪造/越权 `authoritative` 读做 **fail-loud**（抛 `ValueError`），用于零容忍误读场景（见 [08-security.md](./08-security.md#共享状态治理sharedstatestore)）。

### RetryPolicy 与 ReviewQueue

```python
from harness.gate.retry import RetryPolicy
from harness.review import ReviewQueue, ReviewItem, ReviewDecision

retry = RetryPolicy(max_retries=3, backoff=Backoff.exponential(cap=30))
queue = ReviewQueue()                                   # 内存（单进程）
item = queue.submit(ReviewItem(gate_findings=[...]))   # submit 是同步的
decision = await queue.resolve(item, ReviewDecision.CONFIRM, actor="human")  # 确认/修正/豁免
```

`ReviewQueue` 默认内存；传 `store=SharedStateStore(...)` 即变持久化（见下）。决策出口可经 `ReviewSink` Protocol 沉淀进 KB：

```python
from harness.review import ReviewQueue, ReviewItem, ReviewSink, ReviewResolution

class MyKBSink(ReviewSink):
    def on_resolve(self, resolution: ReviewResolution, item: ReviewItem) -> None:
        ...  # 落库 / 进知识库

queue = ReviewQueue(human_actors={"human"}, sink=MyKBSink())
```

`resolve()` 只允许 `human_actors` 允许集内的身份（默认 `{"human"}`；可钉到具体身份）；`sink.on_resolve` 异常被吞，不阻断复核主流程（见 [08-security.md](./08-security.md#复核防绕过reviewqueue-与-reviewsink)）。

### 注入业务勾稽规则（GateConfig.rules / rule_specs）

`strict=True` 的自动治理层默认只跑 格式/事实/溯源 校验；业务不变量（如资产负债表
勾稽 A≈L+E）通过 `GateConfig` 注入，由 `_build_gate` 塞进 `LogicReconciler`：

```python
from harness import AgentHarness, GateConfig

# (a) 自定义可调用规则：可访问外部确定性主源，推荐用于 spec/ctx 合并场景
def _tie_out(content, sources): ...        # GateRule 契约 (content, sources) -> list[GateFinding]
gate_cfg = GateConfig(rules=[_tie_out])

# (b) 声明式（仅看交付文本，无法访问 ctx）
gate_cfg = GateConfig(rule_specs=[{
    "kind": "numeric_sum", "id": "balance", "left": "assets",
    "rights": ["liabilities", "equity"], "tolerance": 0.02, "severity": "error",
}])
# (c) 也可从文件加载：rule_specs = load_rule_specs("rules.yaml")

harness = AgentHarness(model=..., strict=True, gate=gate_cfg)
```

声明式 `kind`：`numeric_sum` / `equality` / `range` / `regex_present`；算子只抽取
交付文本里的标签数字。**需要合并外部主源（如 `ctx["values"]`）的勾稽必须用
`rules=可调用`**——声明式引擎看不到该上下文。三者最终都汇入同一个
`LogicReconciler(rules=...)`。

### ReviewQueue 持久化（多进程安全）

```python
from harness import AgentHarness, ReviewConfig
harness = AgentHarness(..., strict=True,
    review=ReviewConfig(backend="file", path=".harness/review.db"))
# backend="file" -> SQLite+WAL，跨 ProcessPoolExecutor 子进程共享复核项；
# 不需持久化时默认 "memory"（纯内存，向后兼容）
```

`backend="redis"` 为高并发生产推荐。`submit` 同步落盘（线程内 `asyncio.run`），
即便 gate 在事件循环内同步调用也安全；`FileBackend` 已开 WAL + `busy_timeout` 防
`database is locked`。

### Gap 3：工具落盘产物的闸门

auto-gate 只校验 `goal_result.final_response`（见 `harness.py` 的 `_apply_gate`），
**不会**校验经工具落盘的 spec/文件。若交付经工具写出，请在工具内**手动驱动**闸门：

```python
from harness.gate import DeterministicGate, LogicReconciler
from harness.review import ReviewQueue

gate = DeterministicGate(validators=[LogicReconciler(rules=[_tie_out])], review_queue=review_queue)
verdict = gate.check(spec_json)            # 校验的是 spec，不是收尾文本
if not verdict.passed:
    review_queue.submit(ReviewItem(gate_findings=[f.as_dict() for f in verdict.findings],
                                   content=spec_json, source="submit_spec"))
```

完整可运行示例见 `examples/spec_submit_governance.py`。

## CLI（harness 命令行）— M6-dep

CLI 已从运行时 SDK 拆到独立工具包 `harness-cli`（`[project.scripts] harness = "harness_cli.main:main"`），用于依赖安全审计与治理块生成/校验。SDK **不内置 CVE 数据库**，而是委托平台审计器，使修复保持人工评审、部署侧负责的边界：

```bash
pip install harness-cli     # 或 pip install -e packages/cli

harness doctor --deps      # 审计已安装依赖的已知 CVE
```

- 优先调用 `uv pip audit`；无 `uv` 时回退 `pip-audit`；二者皆无则提示安装并返回退出码 1。
- 仅做审计入口，实际修复需人工评审（部署侧）。属防翻车清单「依赖安全」的 SDK 侧闭环（见 [13-orchestrator.md](./13-orchestrator.md) 残余风险表）。
- 治理块命令（`harness governance init/check/draft/...`）见 [21-hkma-agentic-governance.md](./21-hkma-agentic-governance.md) §13.4；`draft` 用 LLM 生成初稿（需人工确认），运行时治理仍由 SDK 的 `AgentHarness` + `GovernanceGateway` 强制。

## 下一步

- [02-agent-loop.md](./02-agent-loop.md) - 了解 Agent Loop
- [06-trigger-system.md](./06-trigger-system.md) - 了解 Trigger System
- [08-security.md](./08-security.md) - 了解安全设计
- [13-orchestrator.md](./13-orchestrator.md) - 确定性闸门抽象层设计（多 Agent 编排）
- [09-mcp-integration.md](./09-mcp-integration.md) - MCP 协议集成
- [10-loop-engineering.md](./10-loop-engineering.md) - Loop Engineering 完整指南
