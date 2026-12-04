"""
Main AgentHarness class - The primary SDK entry point.

This is the main interface users interact with to create and run agents.
"""

import logging
import os
from collections.abc import AsyncIterator, Callable
from pathlib import Path
from typing import Any

from harness.core.agent_loop import AgentLoop, LoopConfig
from harness.core.hooks import HookPoint, LifecycleHook
from harness.core.observability import ObservabilityManager
from harness.llm.anthropic import AnthropicClient
from harness.llm.base import LLMClient, ToolDefinition
from harness.llm.openai import OpenAIClient
from harness.mcp import MCPManager, MCPServerConfig, MCPServerInfo
from harness.memory.context_builder import ContextBuilder, ContextConfig
from harness.memory.session import SessionManager
from harness.memory.store import FileSessionStore, SQLiteSessionStore
from harness.progress import create_progress_handler
from harness.sdk.config import (
    GateConfig,
    HarnessConfig,
    ReviewConfig,
    RoutingConfig,
    StateConfig,
)
from harness.skills import (
    ProgressiveSkillLoader,
    Skill,
    SkillInjector,
    SkillLoader,
    SkillMetadata,
    SkillRegistry,
)
from harness.tools.base import Tool
from harness.tools.executor import ExecutorConfig, ToolExecutor
from harness.tools.permissions import PermissionSet
from harness.tools.registry import ToolRegistry
from harness.types import (
    CostConfig,
    DocumentTooLargeError,
    LoopResult,
    LoopSnapshot,
    LoopState,
    ProgressCallback,
    Session,
    StreamEvent,
)

logger = logging.getLogger(__name__)


class AgentHarness:
    """
    The main Harness SDK class.

    This class provides a simple interface to create and run AI agents
    that can use tools, maintain memory, and execute complex tasks.

    Example with OpenAI-compatible provider (推荐):
        ```python
        from harness import AgentHarness, ReadTool

        agent = AgentHarness(
            model="gpt-4o",
            api_key="your-api-key",
            base_url="https://api.your-provider.com/v1",  # 可自定义端点
            tools=[ReadTool()],
        )

        result = await agent.run("Read the main.py file")
        print(result.content)
        ```

    Example with Anthropic:
        ```python
        agent = AgentHarness(
            model="claude-sonnet-4-6",
            provider="anthropic",
            tools=[ReadTool()],
        )
        ```

    Example with custom LLM:
        ```python
        agent = AgentHarness(
            llm_client=MyCustomLLMClient(),
            tools=[ReadTool()],
        )
        ```
    """

    def __init__(
        self,
        model: str = "gpt-4o",
        api_key: str | None = None,
        provider: str = "openai",
        base_url: str | None = None,
        tools: list[Tool] | None = None,
        config: HarnessConfig | None = None,
        llm_client: LLMClient | None = None,
        routing: RoutingConfig | None = None,
        extra_headers: dict[str, str] | None = None,
        **kwargs,
    ):
        """
        Initialize the Harness agent.

        Args:
            model: LLM model to use (e.g., "gpt-4o", "claude-sonnet-4-6")
            api_key: API key (or set environment variable)
            provider: LLM provider - "openai"(推荐), "anthropic", or "custom"
            base_url: Custom API endpoint (for third-party providers, local LLMs, Azure, etc.)
            extra_headers: Extra HTTP headers for LLM requests (e.g. opencode
                zen/go requires `x-opencode-session`)
            tools: List of tools to make available
            config: Full configuration object
            llm_client: Custom LLM client instance (overrides provider detection)
            routing: Routing configuration for cost optimization (optional)
            **kwargs: Additional config options
        """
        # Merge config
        if config:
            self.config = config
            if extra_headers:
                from dataclasses import replace

                self.config = replace(
                    config,
                    extra_headers={**config.extra_headers, **extra_headers},
                )
        else:
            self.config = HarnessConfig(
                model=model,
                api_key=api_key,
                provider=provider,
                base_url=base_url,
                extra_headers=extra_headers or {},
                routing=routing,
                **kwargs,
            )

        # Initialize LLM client
        if llm_client:
            self._llm = llm_client
        else:
            self._llm = self._create_llm_client()

        # Initialize tool registry
        self._tool_registry = ToolRegistry()
        if tools:
            import logging

            _logger = logging.getLogger(__name__)
            for tool in tools:
                try:
                    self._tool_registry.register(tool)
                    _logger.debug(f"Registered tool: {tool.name}")
                except ValueError as e:
                    _logger.warning(f"Failed to register tool: {e}")

        # Initialize tool executor
        self._tool_executor = ToolExecutor(
            self._tool_registry,
            ExecutorConfig(timeout=self.config.tool_timeout),
        )

        # Initialize session storage
        self._session_store = self._create_session_store()

        # Initialize session manager
        self._session_manager = SessionManager(self._session_store)

        # Initialize observability
        self._observability = self._setup_observability()

        # Get resolved context window
        context_window = self.config.get_context_window()

        # Initialize context builder with context window
        self._context_builder = ContextBuilder(
            config=ContextConfig(
                max_tokens=context_window,
                system_prompt=self.config.system_prompt,
                window_size=self.config.session_window,
            )
        )

        # Initialize agent loop
        self._loop = AgentLoop(
            llm_client=self._llm,
            tool_executor=self._tool_executor,
            context_builder=self._context_builder,
            session_manager=self._session_manager,
            config=LoopConfig(
                max_iterations=self.config.max_iterations,
                timeout_per_tool=self.config.tool_timeout,
                security_config=self.config.security,
                cost_config=self._create_cost_config(),
                offload_config=self._create_offload_config(),
                enable_offload=self.config.offload.enabled if self.config.offload else True,
                working_directory=self.config.sandbox_workspace,
                step_budget_config=self.config.step_budget,  # 传递 step_budget 配置
                memory_md_path=self.config.memory_md_path,  # 传递 memory_md_path
            ),
        )

        # Initialize skill system with progressive loading
        self._skill_registry = SkillRegistry()
        self._skill_loader = SkillLoader(self._skill_registry)  # Keep for explicit loading
        self._progressive_loader = ProgressiveSkillLoader()
        self._skill_metadata: list[SkillMetadata] = []
        self._skill_metadata_by_name: dict[str, SkillMetadata] = {}  # Quick lookup by name
        self._activated_skills: set[str] = set()  # Track explicitly activated skills
        self._skill_injector = SkillInjector(self._skill_registry)
        self._load_skill_metadata()  # Level 1: Load metadata only

        # Initialize MCP manager
        self._mcp_manager = MCPManager(
            tool_registry=self._tool_registry,
            auto_load_configs=True,  # Auto-load from mcp.json
        )

        # Initialize guardrails if configured
        self._init_guardrails()

        # Build governance layer (deterministic gate / shared state / review).
        # strict=True turns it on; off by default => zero migration for existing apps.
        # Order matters: review queue must exist before the gate references it.
        self._require_strict_if_env()
        self._review_queue = self._build_review_queue()
        self._gate = self._build_gate()
        self._state_store = self._build_state_store()

        # Thread the deterministic gate into the loop so side-effect tools
        # (write/edit/bash) are gated before mutating state.
        self._loop.gate = self._gate

        # Agent 治理（设计稿 §4.3 / §6.4）：strict 下治理块是硬门槛。
        # **惰性装配**：工具可在构造之后注册（register_tool），构造期注册表尚未完整，
        # 规则 1（工具须在注册表中）无法判定。首次使用时编译一次并缓存。
        self._governance: Any = None
        self._governance_setup: Any = None
        # 治理网关（策略级，跨 run 复用）；per-run 状态在 RunContext 里。
        self._governance_gateway: Any = None

        # F: observability — lightweight counters for governance outcomes so the
        # interception rate, failure distribution and review backlog are queryable.
        from harness.gate.metrics import GateMetrics

        self._gate_metrics = GateMetrics()
        # F: if OTel metrics export was configured (ObservabilityManager setup
        # above), bind the gate counters to the global meter for export. No-op
        # when metrics export is disabled or OTel is unavailable.
        self._gate_metrics.configure_otel()

    def _create_session_store(self):
        """Create session store based on storage config."""
        storage_config = self.config.storage

        if storage_config is None:
            # Default: file-based storage
            memory_dir = Path(self.config.memory_dir)
            memory_dir.mkdir(parents=True, exist_ok=True)
            return FileSessionStore(str(memory_dir / "sessions"))

        if storage_config.type == "sqlite":
            # Ensure directory exists
            sqlite_path = Path(storage_config.sqlite_path)
            sqlite_path.parent.mkdir(parents=True, exist_ok=True)

            if storage_config.async_mode:
                try:
                    from harness.memory.store import AsyncSQLiteSessionStore

                    return AsyncSQLiteSessionStore(
                        str(sqlite_path),
                        pool_size=storage_config.pool_size,
                    )
                except ImportError:
                    # Fall back to sync SQLite
                    return SQLiteSessionStore(str(sqlite_path))
            else:
                return SQLiteSessionStore(str(sqlite_path))
        else:
            # File-based storage
            storage_dir = Path(storage_config.storage_dir)
            storage_dir.mkdir(parents=True, exist_ok=True)
            return FileSessionStore(str(storage_dir))

    def _setup_observability(self) -> ObservabilityManager | None:
        """Set up observability based on config."""
        obs_config = self.config.observability

        if obs_config is None:
            # Default: disabled
            return None

        manager = ObservabilityManager(config=obs_config)
        if obs_config.enabled:
            manager.setup()
        return manager

    def _create_cost_config(self) -> CostConfig | None:
        """Create cost config from HarnessConfig."""
        cost_control = self.config.cost_control

        if cost_control is None:
            return None

        return CostConfig(
            max_tokens_per_session=cost_control.max_tokens_per_session,
            max_tool_calls_per_session=cost_control.max_tool_calls_per_session,
            max_iterations_per_request=cost_control.max_iterations_per_request,
            daily_token_limit=cost_control.daily_token_limit,
            hourly_request_limit=cost_control.hourly_request_limit,
            global_daily_budget_usd=cost_control.global_daily_budget_usd,
            auto_throttle=cost_control.auto_throttle,
            fallback_model=cost_control.fallback_model or "gpt-4o-mini",
            context_reduction_ratio=cost_control.context_reduction_ratio,
            warning_threshold=cost_control.warning_threshold,
        )

    def _create_offload_config(self):
        """Create offload config from HarnessConfig."""
        from harness.core.output_offload import OffloadConfig as CoreOffloadConfig

        offload = self.config.offload

        if offload is None:
            # Default: larger threshold to avoid offloading most outputs
            return CoreOffloadConfig(
                size_threshold_chars=50000,
                preview_length=500,
            )

        return CoreOffloadConfig(
            size_threshold_chars=offload.size_threshold_chars,
            preview_length=offload.preview_length,
        )

    def _validate_document_sizes(self, prompt: str | list[dict[str, Any]]) -> None:
        """
        Validate document sizes in the prompt.

        Checks each document against configured limits and performs the configured
        action (warn/error/truncate) when limits are exceeded.

        Args:
            prompt: User input - can be text or multimodal content

        Raises:
            DocumentTooLargeError: When document_size_action="error" and a document exceeds limit
        """
        import base64

        if isinstance(prompt, str):
            return

        if not isinstance(prompt, list):
            return

        total_size = 0
        context_window = self.config.get_context_window()
        warnings_list = []

        for block in prompt:
            if not isinstance(block, dict):
                continue

            if block.get("type") != "document":
                continue

            source = block.get("source", {})
            data = source.get("data", "")
            filename = block.get("filename", "document")

            try:
                decoded = base64.b64decode(data)
                doc_size = len(decoded)
                total_size += doc_size

                # Check single document size
                if doc_size > self.config.max_document_size:
                    msg = (
                        f"Document '{filename}' ({doc_size / 1024 / 1024:.1f}MB) "
                        f"exceeds limit ({self.config.max_document_size / 1024 / 1024:.1f}MB)"
                    )

                    if self.config.document_size_action == "error":
                        raise DocumentTooLargeError(
                            filename, doc_size, self.config.max_document_size
                        )
                    elif self.config.document_size_action == "warn":
                        warnings_list.append(msg)
                        logger.warning(msg)
                    # truncate action is handled at conversion time
            except DocumentTooLargeError:
                raise
            except Exception as e:
                logger.warning(f"Failed to check document '{filename}' size: {e}")

        # Check total documents size
        if total_size > self.config.max_total_documents_size:
            msg = (
                f"Total document size ({total_size / 1024 / 1024:.1f}MB) exceeds limit "
                f"({self.config.max_total_documents_size / 1024 / 1024:.1f}MB)"
            )
            if self.config.document_size_action == "error":
                raise DocumentTooLargeError(
                    "total", total_size, self.config.max_total_documents_size
                )
            elif self.config.document_size_action == "warn":
                warnings_list.append(msg)
                logger.warning(msg)

        # Token usage warning
        estimated_tokens = total_size / 4  # Rough estimate
        token_threshold = context_window * self.config.document_token_warning_ratio
        if estimated_tokens > token_threshold:
            logger.warning(
                f"Documents may use ~{estimated_tokens / 1000:.0f}K tokens "
                f"({estimated_tokens / context_window * 100:.0f}% of "
                f"{context_window / 1000:.0f}K context window), "
                f"leaving limited space for response"
            )

    def _create_llm_client(
        self,
        model: str | None = None,
        provider: str | None = None,
        api_key: str | None = None,
        base_url: str | None = None,
        extra_headers: dict[str, str] | None = None,
    ) -> LLMClient:
        """
        Create an LLM client based on config.

        This is the unified method for creating LLM clients, used by both
        standard agent creation and routing downstream clients.

        Reuses model_presets.py for provider auto-detection when provider="auto".

        Args:
            model: Model name (defaults to config.model)
            provider: Provider type - "anthropic", "openai", or "auto" (uses model_presets)
            api_key: API key (defaults to config.api_key)
            base_url: API base URL (defaults to config.base_url)
            extra_headers: Extra request headers (defaults to config.extra_headers)

        Returns:
            LLMClient instance (AnthropicClient or OpenAIClient)
        """
        # If routing is configured and no override, create routing client
        if self.config.routing and model is None:
            return self._create_routing_client()

        # Resolve effective values (override or fallback to config)
        effective_model = model or self.config.model
        effective_provider = provider or self.config.provider
        effective_api_key = api_key or self.config.api_key
        effective_base_url = base_url or self.config.base_url
        effective_extra_headers = (
            extra_headers if extra_headers is not None else self.config.extra_headers
        )
        max_tokens = self.config.get_max_tokens()

        # Use model_presets for provider auto-detection
        if effective_provider == "auto":
            from harness.model_presets import get_model_preset

            preset = get_model_preset(effective_model)
            effective_provider = preset.provider

        # Create client based on provider
        if effective_provider == "anthropic":
            return AnthropicClient(
                api_key=effective_api_key,
                model=effective_model,
                max_tokens=max_tokens,
                temperature=self.config.temperature,
                tool_result_role=self.config.tool_result_role,
                extra_headers=effective_extra_headers,
            )
        else:
            # OpenAI format (including third-party compatible APIs)
            return OpenAIClient(
                api_key=effective_api_key,
                model=effective_model,
                base_url=effective_base_url,
                max_tokens=max_tokens,
                temperature=self.config.temperature,
                extra_headers=effective_extra_headers,
            )

    def _create_routing_client(self) -> LLMClient:
        """Create a routing LLM client for cost optimization."""
        from harness.llm.routing import RoutingLLMClient

        routing_config = self.config.routing

        # Create downstream clients using unified _create_llm_client
        high_client = self._create_llm_client(
            model=routing_config.high_model,
            provider=routing_config.high_provider,
            api_key=routing_config.high_api_key,
            base_url=routing_config.high_base_url,
            extra_headers=self.config.extra_headers,
        )
        low_client = self._create_llm_client(
            model=routing_config.low_model,
            provider=routing_config.low_provider,
            api_key=routing_config.low_api_key,
            base_url=routing_config.low_base_url,
            extra_headers=self.config.extra_headers,
        )

        return RoutingLLMClient(
            config=routing_config,
            high_client=high_client,
            low_client=low_client,
        )

    def _load_skill_metadata(self) -> None:
        """
        Load skill metadata only (Level 1 progressive loading).

        This scans skill directories and loads only frontmatter (~50 tokens/skill),
        not the full content. Full content is loaded on-demand in run().
        """
        import logging

        from harness.skills.loader import DEFAULT_SKILL_PATHS

        logger = logging.getLogger(__name__)
        logger.info(f"[AgentHarness] _load_skill_metadata called, id={id(self)}")

        for directory in DEFAULT_SKILL_PATHS:
            if directory.exists():
                skills = self._progressive_loader.discover_skills(directory)
                logger.info(
                    f"[AgentHarness] Discovered {len(skills)} skills from {directory}: "
                    f"{[m.name for m in skills]}"
                )
                # Add only unique skills (avoid duplicates across directories)
                for meta in skills:
                    if meta.name not in self._skill_metadata_by_name:
                        self._skill_metadata.append(meta)
                        self._skill_metadata_by_name[meta.name] = meta
                    else:
                        logger.info(
                            f"[AgentHarness] Skipping duplicate skill: {meta.name} from {meta.path}"
                        )

        logger.info(
            f"[AgentHarness] Total skills in _skill_metadata: {len(self._skill_metadata)}, "
            f"unique names: {len(self._skill_metadata_by_name)}"
        )

    def _load_skills(self) -> None:
        """
        Load skills from default directories (full content).

        Deprecated: Use _load_skill_metadata() for progressive loading.
        Kept for backward compatibility with explicit loading scenarios.
        """
        self._skill_loader.load_defaults()

    def _governance_enabled(self) -> bool:
        """治理是否启用。`governance_enabled` 显式覆盖，否则跟随 `strict`。"""
        if self.config.governance_enabled is not None:
            return self.config.governance_enabled
        return self.config.strict

    def _tool_definitions(self, prompt: str | None = None) -> list[ToolDefinition]:
        """构建本轮模型可见的工具定义（按注入技能收窄）。

        这是**暴露**过滤，不是授权：真正的放行/阻断仍由治理网关裁决。
        没有技能被注入时维持全量；交集为空时兜底全量，避免 agent 无工具可用。
        """
        allowed = self._skill_injector.get_tool_filter(prompt)
        all_tools = self._tool_registry.get_all()
        exposed = [tool for tool in all_tools if allowed(tool.name)]
        if not exposed and all_tools:
            logger.warning(
                "Skill tool filter excluded all %d tools; exposing all "
                "(exposure only, authorization stays in the gateway)",
                len(all_tools),
            )
            exposed = all_tools
        logger.info(
            "Tool registry has %d tools; exposing %d (skills: %s)",
            len(all_tools),
            len(exposed),
            [s.name for s in self._skill_injector.select_skills(prompt)] or "-",
        )
        return [
            ToolDefinition(
                name=tool.name,
                description=tool.description,
                input_schema=tool.input_schema,
            )
            for tool in exposed
        ]

    def _build_governance(self) -> Any:
        """装配 Agent 治理策略（设计稿 §4.3 / §6.4）。

        strict=False → 完全不触碰治理路径（零迁移）。
        strict=True  → 治理块缺失或校验不过 → **拒绝执行**（fail-closed）。

        惰性：首次调用时编译并缓存。工具注册在构造之后（`register_tool`），
        构造期注册表尚未完整，规则 1 无法判定。
        """
        from harness.governance.assembly import GovernanceSetup, assemble_governance

        if not self._governance_enabled():
            return GovernanceSetup(policy=None)

        agent_id = self.config.governance_agent_id
        if not agent_id:
            raise RuntimeError(
                "strict=True 需要指定治理身份（governance_agent_id）。"
                "治理身份由部署方预先指定，不随运行时技能命中变化"
                "（否则提示词注入可改变本次运行的授权集）。"
            )

        known = {t.name for t in self._tool_registry.get_all()}
        setup = assemble_governance(
            list(self._skill_metadata),
            agent_id=agent_id,
            known_tool_names=known,
        )
        if setup.policy is None:
            raise RuntimeError(
                "治理装配失败（strict 模式下治理块是硬门槛）：\n  - "
                + "\n  - ".join(setup.errors)
            )
        conflicts = self._check_declaration_conflicts(setup.policy)
        if conflicts:
            raise RuntimeError(
                "治理装配失败（strict 模式下治理块是硬门槛）：\n  - "
                + "\n  - ".join(conflicts)
            )
        logger.info(
            "[AgentHarness] 治理已装配：agent_id=%s tools=%d steps=%d material=%s",
            setup.policy.agent_id,
            len(setup.policy.tools),
            len(setup.policy.workflow.steps),
            setup.policy.material,
        )
        return setup

    @property
    def last_run_id(self) -> str | None:
        """最近一次 run 的治理 run_id（治理未启用时为 None）。

        客户端退出时用它写 run 级标记（`ControlPlane.mark_run`，§10.1/§10.4）。
        """
        ctx = getattr(self._loop, "governance_context", None)
        return getattr(ctx, "run_id", None)

    def governance_policy(self) -> Any:
        """取得治理策略（惰性编译并缓存）。

        Raises:
            RuntimeError: strict 模式下治理块缺失或校验不过（fail-closed）。
        """
        if self._governance is None:
            self._governance = self._build_governance()
        return self._governance.policy

    def _invalidate_governance(self) -> None:
        """丢弃已编译的策略与网关（注册表变化后强制重新装配）。

        同时把执行路径上的旧网关摘掉——否则会继续用**过期策略**做判定
        （新注册的工具永远不可达，或已删除的工具仍然可调）。
        """
        self._governance = None
        self._governance_setup = None
        if self._governance_gateway is not None:
            self._governance_gateway = None
            self._loop.governance_gateway = None
            self._loop.governance_context = None
            self._tool_executor.governance = None

    def _check_declaration_conflicts(self, policy: Any) -> list[str]:
        """核对注册表里工具的代码声明与治理块声明（§7.3 / §6.4.2）。

        两侧都声明了却不一致 → 登记有误，**编译期拒绝**（不能猜哪个对）。
        """
        from harness.governance.declarations import check_declaration_conflicts

        problems: list[str] = []
        for tool in self._tool_registry.get_all():
            spec = policy.tool_by_name(tool.name)
            if spec is None:
                continue
            for conflict in check_declaration_conflicts(tool, spec):
                problems.append(f"治理声明冲突：{conflict}")
        return problems

    def governance_gateway(self) -> Any:
        """取得治理网关（惰性装配并缓存）。

        网关是**策略级**对象：白名单 / 约束 / 限额等来自编译后的策略，
        per-run 状态（步骤游标、计数）在 `RunContext` 里，随
        `ToolContext.metadata` 送达执行路径（§4.4）。

        装配完成后注入两处：
        - `AgentLoop.governance_gateway`：每个 run 重建运行上下文
        - `ToolExecutor.governance`：所有工具调用的**单入口**判定（§7.1）
        """
        if self._governance_gateway is not None:
            return self._governance_gateway

        from harness.governance.approval import ApprovalManager
        from harness.governance.control import ControlPlane
        from harness.governance.events import GovernanceEventLog
        from harness.governance.gateway import GovernanceGateway
        from harness.security.sandbox import LightweightSandbox
        from harness.security.validation import FileInputValidator

        policy = self.governance_policy()
        if policy is None:
            return None

        event_log = GovernanceEventLog()
        approval = ApprovalManager(
            timeout_seconds=policy.limits.approval_timeout_seconds,
            event_log=event_log,
        )
        control = ControlPlane()
        gateway = GovernanceGateway(
            policy,
            approval=approval,
            permissions=PermissionSet.sandbox(
                self.config.sandbox_workspace or os.getcwd()
            ),
            control=control,
            event_log=event_log,
            review_queue=self._review_queue,
            # 沙箱与文件校验从 `ToolGateHook` 迁入流水线（§7.1 / §7.2 第 6 步）
            sandbox=LightweightSandbox(),
            file_validator=FileInputValidator(),
            working_directory=self.config.sandbox_workspace or os.getcwd(),
        )
        self._governance_gateway = gateway
        self._loop.governance_gateway = gateway
        self._tool_executor.governance = gateway
        return gateway

    def _require_strict_if_env(self) -> None:
        """Fail fast when ops require governance but it is off."""
        if os.getenv("HARNESS_REQUIRE_STRICT") == "1" and not self.config.strict:
            raise RuntimeError(
                "HARNESS_REQUIRE_STRICT=1 but HarnessConfig.strict=False. "
                "Regulated/financial scenarios must enable the governance layer "
                "(strict=True)."
            )

    def _build_gate(self) -> Any | None:
        """Build the deterministic gate when governance is enabled."""
        if not self.config.strict and self.config.gate is None:
            return None
        from harness.gate import DeterministicGate, FactGrounder, FormatValidator, LogicReconciler
        from harness.gate.reconciliation import Reconciler

        gc = self.config.gate or GateConfig()
        if not gc.enable:
            return None
        from harness.gate.declarative import compile_rule_specs, load_rule_specs

        rules: list[Any] = list(gc.rules or [])
        if gc.rule_specs:
            rules.extend(compile_rule_specs(gc.rule_specs))
        if gc.rules_path:
            rules.extend(compile_rule_specs(load_rule_specs(gc.rules_path)))
        return DeterministicGate(
            validators=[
                FormatValidator(),
                FactGrounder(
                    block_on_unsourced=gc.block_on_unsourced,
                    min_content_len=gc.min_content_len,
                ),
                LogicReconciler(rules=rules),
            ],
            reconciler=Reconciler(),
            review_queue=self._review_queue,
        )

    def _build_state_store(self) -> Any | None:
        """Build shared state when governance is enabled."""
        if not self.config.strict and self.config.state is None:
            return None
        from harness.state import create_state_store
        from harness.state.base import ItemStatus, WriteKind

        sc = self.config.state or StateConfig()
        # H3: under governance, authoritative (decision) writes are restricted to
        # the control layer via the verifier. Authorization is on the *write
        # channel* (``writer_id``, falling back to ``source_agent``), not the
        # author — so the orchestrator can persist a role's decision on its
        # behalf (source_agent=role, writer_id="harness") without granting every
        # role direct authoritative write access.
        allowed_sources = {"harness", "review_queue"}
        write_verifier = (
            lambda item: (
                getattr(item, "effective_writer", None) in allowed_sources
                and getattr(item, "kind", None) == WriteKind.AUTHORITATIVE
                and getattr(item, "status", None) == ItemStatus.CONFIRMED
            )
            if self.config.strict
            else None
        )
        # H: read-side guard. In strict mode, an authoritative item whose write
        # channel is NOT in the allowlist (i.e. written around the write
        # verifier) is dropped from reads, so other agents never consume a
        # forged/stale decision.
        read_verifier = (
            lambda item: not (
                getattr(item, "kind", None) == WriteKind.AUTHORITATIVE
                and getattr(item, "effective_writer", None) not in allowed_sources
            )
            if self.config.strict
            else None
        )
        return create_state_store(
            sc.backend,
            path=sc.path,
            url=sc.url,
            verifier=write_verifier,
            read_verifier=read_verifier,
            # M6-A: under strict (financial-grade) governance, a forged/stale
            # authoritative item must fail loud on read, not be silently dropped.
            read_verifier_raise=self.config.strict,
        )

    def _build_review_queue(self) -> Any | None:
        """Build the human-in-the-loop review queue when governance is enabled."""
        if not self.config.strict and self.config.review is None:
            return None
        from harness.review import ReviewQueue
        from harness.state import create_state_store

        rc = self.config.review or ReviewConfig()
        if not rc.enabled:
            return None
        if rc.backend == "memory":
            return ReviewQueue()
        # Durable + cross-process: back the queue with a SharedStateStore.
        store = create_state_store(rc.backend, path=rc.path, url=rc.url)
        return ReviewQueue(store=store)

    def _apply_gate(self, content: str | None, session: Any = None) -> Any | None:
        """Run the deterministic gate over a candidate delivery.

        Provenance is auto-collected from tool messages (dual-channel sourcing);
        explicit `sources=` would take precedence in a direct gate call.
        """
        if self._gate is None or not content:
            return None
        provenance: list[str] = []
        if session is not None:
            for m in getattr(session, "messages", []):
                if getattr(m, "role", None) == "tool" and getattr(m, "content", None):
                    provenance.append(m.content)
        from harness.core.observability import traced_operation

        with traced_operation(
            "gate.apply", {"gate.has_sources": bool(provenance)}
        ) as span:
            verdict = self._gate.check(content, sources=provenance)
            self._gate_metrics.record(verdict)
            if span is not None:
                span.set_attr("gate.passed", verdict.passed)
                span.add_event(
                    "gate.isolated" if not verdict.passed else "gate.passed",
                    {"findings": len(getattr(verdict, "findings", []) or [])},
                )
        # G: escalate critical (ERROR-severity) findings into the human review
        # queue so a blocked delivery has an explicit escalation path. Escalation
        # failures must never break the (already isolated) delivery, so they are
        # swallowed and logged.
        if (
            not verdict.passed
            and self._review_queue is not None
            and hasattr(self._review_queue, "escalate_from_verdict")
        ):
            try:
                self._review_queue.escalate_from_verdict(verdict, content=content, source="gate")
            except Exception:  # noqa: BLE001
                import logging

                logging.getLogger(__name__).warning(
                    "gate escalation to review queue failed", exc_info=True
                )
        return verdict

    @property
    def shared_state(self) -> Any | None:
        """Shared state store (Blackboard), or None when governance is off.

        Multi-agent roles coordinate through this instead of passing text.
        """
        return self._state_store

    def gate_metrics(self) -> dict[str, object]:
        """F: queryable governance observability snapshot.

        Returns interception counters plus the review-queue backlog so callers
        (and a future UI) can observe 拦截率 / 闸失败分布 / 复核积压 without
        scraping logs.
        """
        backlog = None
        if self._review_queue is not None and hasattr(self._review_queue, "pending"):
            backlog = len(self._review_queue.pending())
        return self._gate_metrics.snapshot(review_backlog=backlog)  # type: ignore[attr-defined]

    def _init_guardrails(self) -> None:
        """Initialize guardrails hook if configured."""
        guardrails_config = self.config.guardrails
        if guardrails_config is None:
            return

        # Check if guardrails is enabled
        if not getattr(guardrails_config, "enabled", False):
            return

        try:
            from harness.guardrails import GuardrailHook

            hook = GuardrailHook(guardrails_config)
            self.add_hook(hook)

        except ImportError as e:
            import logging

            logger = logging.getLogger(__name__)
            logger.warning(
                f"Guardrails not available (missing dependencies): {e}. "
                "Install with: pip install presidio-analyzer presidio-anonymizer"
            )

    def load_skills_from_dir(self, directory: Path) -> int:
        """
        Load skills from a specific directory using progressive loading.

        This method discovers skill metadata (frontmatter only) from the given
        directory. Full skill content is loaded on-demand when:
        - The skill is activated via activate_skill()
        - The skill matches user input during run()

        Args:
            directory: Path to directory containing skill files

        Returns:
            Number of skills discovered (metadata only)
        """
        directory = Path(directory)
        if not directory.exists():
            import logging

            logger = logging.getLogger(__name__)
            logger.warning(f"Skill directory does not exist: {directory}")
            return 0

        # Level 1: Discover metadata only
        skills = self._progressive_loader.discover_skills(directory)
        count = 0
        for meta in skills:
            # Skip if already discovered
            if meta.name in self._skill_metadata_by_name:
                continue
            self._skill_metadata.append(meta)
            self._skill_metadata_by_name[meta.name] = meta
            count += 1

        import logging

        logger = logging.getLogger(__name__)
        logger.info(f"Discovered {count} skills from {directory} (metadata only)")

        return count

    def activate_skill(self, skill_name: str) -> bool:
        """
        Activate a skill by name.

        This will load the full skill content if not already loaded,
        then activate it in the registry.

        Args:
            skill_name: Name of the skill to activate

        Returns:
            True if activated successfully
        """
        # Track explicitly activated skill
        self._activated_skills.add(skill_name)

        # Check if skill is already registered with full content
        if skill_name in self._skill_registry:
            return self._skill_registry.activate(skill_name)

        # Find skill metadata and load full content
        meta = self._skill_metadata_by_name.get(skill_name)
        if meta is None:
            import logging

            logger = logging.getLogger(__name__)
            logger.warning(f"Skill not found: {skill_name}")
            return False

        # Level 2: Load full content on activation
        skill = self._progressive_loader.load_full_content(meta)
        if skill is None:
            import logging

            logger = logging.getLogger(__name__)
            logger.warning(f"Failed to load skill content: {skill_name}")
            return False

        # Register and activate
        self._skill_registry.register(skill)
        return self._skill_registry.activate(skill_name)

    def deactivate_skill(self, skill_name: str) -> bool:
        """
        Deactivate a skill by name.

        Args:
            skill_name: Name of the skill to deactivate

        Returns:
            True if deactivated successfully
        """
        self._activated_skills.discard(skill_name)
        return self._skill_registry.deactivate(skill_name)

    def get_matching_skills(self, user_input: str) -> list:
        """
        Get skills that match the user input.

        Args:
            user_input: User's input text

        Returns:
            List of matching skills
        """
        return self._skill_registry.find_matching_skills(user_input)

    def list_skills(self) -> list[Skill]:
        """
        List all registered skills (with full content loaded).

        Returns:
            List of all skills with full content
        """
        return self._skill_registry.list_skills()

    def list_discovered_skills(self) -> list[SkillMetadata]:
        """
        List all discovered skills (metadata only, Level 1).

        This returns all skills that have been discovered from skill directories,
        including those whose full content hasn't been loaded yet.

        Returns:
            List of skill metadata
        """
        return self._skill_metadata.copy()

    def get_skill(self, name: str) -> Skill | None:
        """
        Get a skill by name.

        Args:
            name: Skill name

        Returns:
            Skill instance or None if not found
        """
        return self._skill_registry.get(name)

    # -------------------------------------------------------------------------
    # MCP Methods
    # -------------------------------------------------------------------------

    async def add_mcp_server(
        self,
        name: str,
        command: str | None = None,
        url: str | None = None,
        config: dict | None = None,
    ) -> MCPServerInfo:
        """
        Add and connect to an MCP server.

        MCP (Model Context Protocol) servers provide additional tools and resources
        that the agent can use. This method adds a server configuration and
        immediately connects to it.

        Args:
            name: Server name (used to identify the server)
            command: Stdio command to launch the server (e.g., "mcp-server-filesystem")
            url: HTTP URL for HTTP transport servers
            config: Full server configuration dict (alternative to command/url)

        Returns:
            MCPServerInfo after successful connection

        Raises:
            ValueError: If no valid transport configuration is provided
            RuntimeError: If connection fails

        Example:
            ```python
            agent = AgentHarness()

            # Stdio transport
            info = await agent.add_mcp_server(
                "filesystem",
                command="mcp-server-filesystem",
                config={"args": ["/workspace"]}
            )

            # HTTP transport
            info = await agent.add_mcp_server(
                "remote",
                url="http://api.example.com/mcp"
            )
            ```
        """
        if config:
            server_config = MCPServerConfig.from_dict(name, config)
        elif command:
            server_config = MCPServerConfig(
                name=name,
                transport="stdio",
                command=command,
            )
        elif url:
            server_config = MCPServerConfig(
                name=name,
                transport="http",
                url=url,
            )
        else:
            raise ValueError("Must provide command, url, or config")

        self._mcp_manager.add_server(server_config)
        return await self._mcp_manager.connect_server(name)

    def remove_mcp_server(self, name: str) -> bool:
        """
        Remove an MCP server configuration.

        Note: This only removes the configuration. To disconnect a connected
        server, use disconnect_mcp_server() first.

        Args:
            name: Server name to remove

        Returns:
            True if server was removed, False if not found
        """
        return self._mcp_manager.remove_server(name)

    async def disconnect_mcp_server(self, name: str) -> bool:
        """
        Disconnect from an MCP server.

        Args:
            name: Server name to disconnect

        Returns:
            True if disconnected, False if not connected
        """
        return await self._mcp_manager.disconnect_server(name)

    async def connect_mcp_servers(self) -> dict[str, MCPServerInfo]:
        """
        Connect to all configured MCP servers.

        This connects to all servers that have been added but not yet connected.
        Servers configured in mcp.json are automatically added on initialization.

        Returns:
            Dictionary mapping server names to their info
        """
        return await self._mcp_manager.connect_all()

    async def disconnect_all_mcp_servers(self) -> None:
        """Disconnect from all MCP servers."""
        await self._mcp_manager.disconnect_all()

    def list_mcp_servers(self) -> list[str]:
        """
        List all configured MCP server names.

        Returns:
            List of server names
        """
        return self._mcp_manager.list_server_configs()

    def list_connected_mcp_servers(self) -> list[str]:
        """
        List currently connected MCP servers.

        Returns:
            List of connected server names
        """
        return self._mcp_manager.list_connected_servers()

    def get_mcp_server_config(self, name: str) -> MCPServerConfig | None:
        """
        Get MCP server configuration by name.

        Args:
            name: Server name

        Returns:
            Server configuration or None if not found
        """
        return self._mcp_manager.get_server_config(name)

    def get_mcp_server_tools(self, name: str) -> list:
        """
        Get tools from a connected MCP server.

        Args:
            name: Server name

        Returns:
            List of tool wrappers
        """
        return self._mcp_manager.get_server_tools(name)

    def get_all_mcp_tools(self) -> list:
        """
        Get all tools from all connected MCP servers.

        Returns:
            List of all MCP tool wrappers
        """
        tools = []
        for name in self._mcp_manager.list_connected_servers():
            tools.extend(self._mcp_manager.get_server_tools(name))
        return tools

    async def run(
        self,
        prompt: str | list[dict[str, Any]],
        session_id: str | None = None,
        on_progress: ProgressCallback | None = None,
        verbose: bool = False,
        **kwargs,
    ) -> LoopResult:
        """
        Run the agent with a prompt.

        Args:
            prompt: User input - can be text (str) or multimodal content (list of dicts)
                    Multimodal format: [{"type": "text", "text": "..."}, {"type": "image", ...}]
            session_id: Optional session ID for conversation continuity
            on_progress: Optional callback for progress events
            verbose: If True, print progress to console (ignored if on_progress is set)
            **kwargs: Additional options

        Returns:
            LoopResult: Result of the agent execution
        """
        # Validate document sizes before processing
        self._validate_document_sizes(prompt)

        # Set up progress callback
        progress_callback = on_progress
        if progress_callback is None and verbose:
            progress_callback = create_progress_handler("emoji")

        # Level 2: Load full content for matching and activated skills
        matched_metadata = self._progressive_loader.match_skills(prompt, self._skill_metadata)

        # Also include explicitly activated skills that aren't loaded yet
        skills_to_load = {meta.name for meta in matched_metadata}
        skills_to_load.update(self._activated_skills)

        for meta in self._skill_metadata:
            if meta.name in skills_to_load and meta.name not in self._skill_registry:
                skill = self._progressive_loader.load_full_content(meta)
                if skill:
                    self._skill_registry.register(skill)

        # Inject matching skills into system prompt
        enhanced_system_prompt = self._skill_injector.inject_skills(
            self.config.system_prompt,
            prompt,
        )

        # Update context builder with enhanced system prompt
        context_window = self.config.get_context_window()
        self._context_builder = ContextBuilder(
            config=ContextConfig(
                max_tokens=context_window,
                system_prompt=enhanced_system_prompt,
                window_size=self.config.session_window,
                memory_md_path=self.config.memory_md_path,
            )
        )

        # Update the loop's context builder reference
        self._loop.context = self._context_builder

        # 治理：strict 下必须在**执行前**装配网关（fail-closed）。
        # 惰性装配在首次 run 时完成——此时工具注册表已完整（register_tool 可
        # 在构造后调用），规则 1（工具须在注册表中）才可判定。
        if self._governance_enabled():
            self.governance_gateway()

        # Get or create session
        session = self._session_manager.get_or_create(session_id)

        # Get tool definitions (narrowed by the skills injected this turn)
        tool_defs = self._tool_definitions(prompt)

        # Run the loop
        result = await self._loop.run(
            prompt=prompt,
            session=session,
            tools=tool_defs if tool_defs else None,
            on_progress=progress_callback,
        )

        # Save session
        self._session_manager.update_session(result.session)

        # Run deterministic gate (governance) if enabled — attaches verdict.
        verdict = self._apply_gate(result.final_response, result.session)
        if verdict is not None:
            result.gate_verdict = verdict
            result.delivered_content = verdict.delivered_content
            result.reconciliation_report = verdict.reconciliation_report
            # D2/D3: always deliver the governance-quarantined content, never the
            # raw text. Clean deliveries (passed, no unsourced claims) are not
            # touched by the gate; failed or unsourced deliveries are quarantined.
            result.final_response = verdict.delivered_content

        return result

    async def stream(
        self,
        prompt: str,
        session_id: str | None = None,
        on_chunk: Callable[[str], None] | None = None,
        on_progress: ProgressCallback | None = None,
        verbose: bool = False,
    ) -> AsyncIterator[StreamEvent]:
        """
        Stream the agent's response as typed StreamEvent objects.

        Events follow a structured envelope (source/category/seq) for
        composable consumers. Text chunks arrive as type="text" with
        source="agent" and category="text".

        Args:
            prompt: User input
            session_id: Optional session ID for conversation continuity
            on_chunk: Optional callback for each text chunk (raw string)
            on_progress: Optional callback for progress events
            verbose: If True, print progress to console

        Yields:
            StreamEvent with source="agent", category="text" for text chunks

        Yields:
            Text chunks from the response
        """
        progress_callback = on_progress
        if progress_callback is None and verbose:
            progress_callback = create_progress_handler("emoji")

        matched_metadata = self._progressive_loader.match_skills(prompt, self._skill_metadata)
        skills_to_load = {meta.name for meta in matched_metadata}
        skills_to_load.update(self._activated_skills)

        for meta in self._skill_metadata:
            if meta.name in skills_to_load and meta.name not in self._skill_registry:
                skill = self._progressive_loader.load_full_content(meta)
                if skill:
                    self._skill_registry.register(skill)

        enhanced_system_prompt = self._skill_injector.inject_skills(
            self.config.system_prompt,
            prompt,
        )

        context_window = self.config.get_context_window()
        self._context_builder = ContextBuilder(
            config=ContextConfig(
                max_tokens=context_window,
                system_prompt=enhanced_system_prompt,
                window_size=self.config.session_window,
                memory_md_path=self.config.memory_md_path,
            )
        )
        self._loop.context = self._context_builder

        session = self._session_manager.get_or_create(session_id)

        tool_defs = self._tool_definitions(prompt)

        async for chunk in self._stream_with_governance(
            prompt=prompt,
            session=session,
            tool_defs=tool_defs if tool_defs else None,
            on_chunk=on_chunk,
            on_progress=progress_callback,
        ):
            yield chunk

        result = self._loop._stream_result
        if result is not None:
            self._session_manager.update_session(result.session)

            verdict = self._apply_gate(result.final_response, result.session)
            if verdict is not None:
                result.gate_verdict = verdict
                result.delivered_content = verdict.delivered_content
                result.reconciliation_report = verdict.reconciliation_report
                result.final_response = verdict.delivered_content

    async def _stream_with_governance(
        self,
        *,
        prompt,
        session,
        tool_defs,
        on_chunk,
        on_progress,
    ):
        """流式 run 的治理包装：per-run 上下文 + run 事件（§4.4）。

        `stream_run` 是生成器，无法在其内部用 try/finally 收尾，
        因此在调用侧包一层——保证上下文创建与 `run_end` 事件成对出现。
        """
        if self._governance_enabled():
            self.governance_gateway()
        self._loop._begin_governance_run()
        blocked, reason = self._loop._control_blocked()
        if blocked:
            self._loop._cancel_governance_run()
            self._loop._stream_result = self._loop._finalize_governance_result(
                LoopResult(
                    status=LoopState.INTERRUPTED,
                    session=session,
                    error=f"Kill Switch：{reason}",
                )
            )
            self._loop._end_governance_run()
            return
        try:
            async for chunk in self._loop.stream_run(
                prompt=prompt,
                session=session,
                tools=tool_defs,
                on_chunk=on_chunk,
                on_progress=on_progress,
            ):
                yield chunk
        finally:
            result = self._loop._stream_result
            if result is not None:
                self._loop._finalize_governance_result(result)
            self._loop._end_governance_run()

    def run_sync(
        self,
        prompt: str,
        session_id: str | None = None,
        **kwargs,
    ) -> LoopResult:
        """
        Synchronous version of run().

        Note: This should NOT be called from async contexts.
        Use await agent.run() instead.
        """
        import asyncio

        # Robust event loop detection using semantic API
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            # No running loop -> safe to run synchronously
            return asyncio.run(self.run(prompt, session_id, **kwargs))
        else:
            # Running loop exists -> disallow sync call
            raise RuntimeError(
                "run_sync() cannot be called from async context. Use 'await agent.run()' instead."
            )

    async def run_goal(
        self,
        goal: str,
        session_id: str | None = None,
        success_criteria: str | None = None,
        workspace_dir: str = ".",
        max_iterations: int = 50,
        max_context_resets: int = 5,
        timeout_seconds: int = 3600,
        custom_verifier: Callable | None = None,
        on_progress: ProgressCallback | None = None,
        **kwargs,
    ):
        """
        Run the agent in goal-driven mode.

        The agent will continue execution until the goal is achieved
        or a limit is reached (iterations, timeout, cost).

        This implements the Loop Engineering paradigm where agents
        run autonomously until a verifiable goal is achieved.

        Args:
            goal: Description of the goal to achieve
            session_id: Optional session ID for conversation continuity
            success_criteria: Optional specific criteria for success
            workspace_dir: Working directory for execution (for worktree isolation)
            max_iterations: Maximum iterations per context window
            max_context_resets: Maximum context reset attempts
            timeout_seconds: Total execution timeout in seconds
            custom_verifier: Optional custom verification function (async recommended)
            on_progress: Progress callback
            **kwargs: Additional GoalConfig options

        Returns:
            GoalResult with achievement status and execution details

        Example:
            ```python
            agent = AgentHarness(model="claude-sonnet-4-6")

            # Simple goal
            result = await agent.run_goal("Fix all type errors in src/")

            # With custom verification
            async def check_types(result):
                proc = await asyncio.create_subprocess_exec(
                    "mypy", "src/",
                    stdout=asyncio.subprocess.PIPE,
                )
                return (await proc.wait()) == 0

            result = await agent.run_goal(
                goal="Add type hints to all functions",
                custom_verifier=check_types,
            )

            if result.achieved:
                print(f"Goal achieved in {result.total_iterations} iterations!")
            ```

        For more details, see:
            packages/sdk/design/loop-engineering.md
        """
        from harness.loop import GoalConfig, GoalLoop, VerificationMethod

        # Build GoalConfig
        verification_method = (
            VerificationMethod.CUSTOM if custom_verifier else VerificationMethod.LLM
        )

        config = GoalConfig(
            description=goal,
            session_id=session_id,
            success_criteria=success_criteria,
            workspace_dir=workspace_dir,
            max_iterations=max_iterations,
            max_context_resets=max_context_resets,
            timeout_seconds=timeout_seconds,
            verification_method=verification_method,
            custom_verifier=custom_verifier,
            **kwargs,
        )

        # Create and run GoalLoop
        loop = GoalLoop(agent=self, config=config, on_progress=on_progress)
        goal_result = await loop.run()

        # Run deterministic gate (governance) on the final goal delivery.
        verdict = self._apply_gate(goal_result.final_response)
        if verdict is not None:
            goal_result.gate_verdict = verdict
            goal_result.delivered_content = verdict.delivered_content
            goal_result.reconciliation_report = verdict.reconciliation_report
            # D2/D3: always deliver the governance-quarantined content (see run()).
            goal_result.final_response = verdict.delivered_content

        return goal_result

    async def stream_goal(
        self,
        goal: str,
        session_id: str | None = None,
        success_criteria: str | None = None,
        workspace_dir: str = ".",
        max_iterations: int = 50,
        max_context_resets: int = 5,
        timeout_seconds: int = 3600,
        custom_verifier: Callable | None = None,
        on_progress: ProgressCallback | None = None,
        **kwargs,
    ):
        """
        Run the agent in goal-driven mode with streaming output.

        Yields StreamEvent objects:
        - type="text": text chunks from each agent iteration
        - type="goal_iteration": iteration metadata after each agent run
        - type="goal_verification": verification result
        - type="goal_done": goal completed (carries GoalResult)

        Example:
            ```python
            agent = AgentHarness(model="claude-sonnet-4-6")

            async for event in agent.stream_goal("Fix all type errors"):
                if event.type == "text":
                    print(event.text, end="", flush=True)
                elif event.type == "goal_done":
                    result = event.goal_result
                    if result.achieved:
                        print(f"Done in {result.total_iterations} iterations")
            ```
        """
        from harness.loop import GoalConfig, GoalLoop, VerificationMethod

        verification_method = (
            VerificationMethod.CUSTOM if custom_verifier else VerificationMethod.LLM
        )

        config = GoalConfig(
            description=goal,
            session_id=session_id,
            success_criteria=success_criteria,
            workspace_dir=workspace_dir,
            max_iterations=max_iterations,
            max_context_resets=max_context_resets,
            timeout_seconds=timeout_seconds,
            verification_method=verification_method,
            custom_verifier=custom_verifier,
            **kwargs,
        )

        loop = GoalLoop(agent=self, config=config, on_progress=on_progress)

        async for event in loop.stream():
            # Apply gate on goal_done
            if event.type == "goal_done" and event.goal_result is not None:
                goal_result = event.goal_result
                verdict = self._apply_gate(goal_result.final_response)
                if verdict is not None:
                    goal_result.gate_verdict = verdict
                    goal_result.delivered_content = verdict.delivered_content
                    goal_result.reconciliation_report = verdict.reconciliation_report
                    goal_result.final_response = verdict.delivered_content
            yield event

    def register_tool(
        self,
        tool: Tool,
        category: str = "custom",
    ) -> None:
        """
        Register a tool with the agent.

        治理开启时做**注册期校验**（设计稿 §7.3）：工具必须声明
        `capability` 与 `idempotent`——缺声明即拒绝注册，不留 `unknown`
        后门。MCP 工具在治理块里声明，不走这条路径。

        Args:
            tool: Tool instance to register
            category: Category for organization
        """
        if self._governance_enabled():
            from harness.governance.declarations import validate_tool_declaration

            problems = validate_tool_declaration(tool)
            if problems:
                raise ValueError(
                    "工具治理声明不完整（治理开启时拒绝注册）："
                    + "；".join(problems)
                )
        self._tool_registry.register(tool, category)
        # 注册表变了 → 已编译的策略可能过期（规则 1 依赖注册表），
        # 下次 run 重新装配。
        self._invalidate_governance()

    def tool(
        self,
        name: str | None = None,
        description: str | None = None,
    ) -> Callable:
        """
        Decorator to register a function as a tool.

        Example:
            ```python
            @agent.tool(description="Say hello")
            def hello(name: str) -> str:
                return f"Hello, {name}!"
            ```
        """

        def decorator(func: Callable) -> Callable:
            # Create a tool wrapper
            import inspect

            from harness.tools.base import Tool, ToolContext
            from harness.types import ToolResult

            class FunctionTool(Tool):
                def __init__(self, func, name, description):
                    self._func = func
                    self._name = name or func.__name__
                    self._description = description or func.__doc__ or ""

                @property
                def name(self) -> str:
                    return self._name

                @property
                def description(self) -> str:
                    return self._description

                @property
                def input_schema(self) -> dict[str, Any]:
                    # Generate schema from function signature
                    sig = inspect.signature(self._func)
                    properties = {}
                    required = []

                    for param_name, param in sig.parameters.items():
                        if param_name == "self":
                            continue

                        param_type = "string"  # Default
                        if param.annotation != inspect.Parameter.empty:
                            if param.annotation is int:
                                param_type = "integer"
                            elif param.annotation is float:
                                param_type = "number"
                            elif param.annotation is bool:
                                param_type = "boolean"

                        properties[param_name] = {"type": param_type}

                        if param.default == inspect.Parameter.empty:
                            required.append(param_name)

                    return {
                        "type": "object",
                        "properties": properties,
                        "required": required,
                    }

                async def execute(
                    self,
                    arguments: dict[str, Any],
                    context: ToolContext,
                ) -> ToolResult:
                    try:
                        result = self._func(**arguments)
                        return ToolResult(
                            tool_call_id="",
                            success=True,
                            content=str(result),
                        )
                    except Exception as e:
                        return ToolResult(
                            tool_call_id="",
                            success=False,
                            content="",
                            error=str(e),
                        )

            tool_instance = FunctionTool(func, name, description)
            self.register_tool(tool_instance)
            return func

        return decorator

    def get_session(self, session_id: str) -> Session | None:
        """Get an existing session."""
        return self._session_manager.get_session(session_id)

    def clear_session(self, session_id: str) -> None:
        """Clear a session's messages."""
        self._session_manager.clear_session(session_id)

    def interrupt(self) -> None:
        """Interrupt the current execution."""
        self._loop.interrupt()

    def add_hook(
        self,
        hook: LifecycleHook,
        points: list[HookPoint] | None = None,
    ) -> None:
        """
        Register a lifecycle hook.

        Hooks allow custom logic to be injected at key points in the agent loop:
        - Before/after LLM calls
        - Before/after tool execution
        - On errors
        - On loop start/end

        Args:
            hook: The hook to register (subclass of LifecycleHook)
            points: Specific hook points to register for (uses hook.hook_points if None)

        Example:
            ```python
            from harness import AgentHarness, LifecycleHook, HookPoint, HookContext, HookResult

            class MyHook(LifecycleHook):
                @property
                def hook_points(self) -> list[HookPoint]:
                    return [HookPoint.BEFORE_TOOL_EXECUTE]

                async def execute(self, context: HookContext) -> HookResult:
                    print(f"About to execute: {context.tool_name}")
                    return HookResult.continue_()

            agent = AgentHarness()
            agent.add_hook(MyHook())
            ```
        """
        self._loop.add_hook(hook, points)

    def remove_hook(self, hook: LifecycleHook) -> None:
        """
        Unregister a lifecycle hook.

        Args:
            hook: The hook to unregister
        """
        self._loop.remove_hook(hook)

    def create_snapshot(
        self,
        session_id: str | None = None,
        iteration: int = 0,
    ) -> "LoopSnapshot":
        """
        Create a snapshot of the current loop state.

        Snapshots can be used to save progress and resume later.

        Args:
            session_id: Session ID (uses current session if None)
            iteration: Current iteration number

        Returns:
            LoopSnapshot capturing the current state

        Example:
            ```python
            agent = AgentHarness()
            result = await agent.run("Long task...", session_id="my-session")

            # Save snapshot for later
            snapshot = agent.create_snapshot(session_id="my-session")
            snapshot_dict = snapshot.to_dict()

            # Resume later
            from harness import LoopSnapshot
            loaded = LoopSnapshot.from_dict(snapshot_dict)
            ```
        """
        session = None
        if session_id:
            session = self._session_manager.get_session(session_id)
        if session is None:
            session = self._session_manager.get_or_create(session_id)

        return self._loop.create_snapshot(
            session=session,
            iteration=iteration,
        )

    async def restore_from_snapshot(
        self,
        snapshot: LoopSnapshot,
        tools: list[ToolDefinition] | None = None,
        on_chunk: Callable[[str], None] | None = None,
        on_progress: ProgressCallback | None = None,
    ) -> LoopResult:
        """
        Resume execution from a snapshot.

        This allows continuing a previously interrupted execution.

        Args:
            snapshot: Snapshot to resume from
            tools: Available tools (uses registered tools if None)
            on_chunk: Streaming callback
            on_progress: Progress callback

        Returns:
            LoopResult from resumed execution

        Example:
            ```python
            # Save snapshot
            snapshot = agent.create_snapshot(session_id="my-session")

            # Later, resume from snapshot
            result = await agent.restore_from_snapshot(snapshot)
            ```
        """
        # Restore session from snapshot
        session = self._session_manager.get_or_create(snapshot.session_id)
        session.messages = snapshot.messages.copy()

        # Recovery path has no user prompt, so the injected skill set cannot be
        # reconstructed. Keep the full registry: extra exposure is harmless
        # (authorization stays in the governance gateway) and avoids hiding a
        # tool the resumed conversation already relies on.
        tool_defs = tools or [
            ToolDefinition(
                name=t.name,
                description=t.description,
                input_schema=t.input_schema,
            )
            for t in self._tool_registry.get_all()
        ]

        # Resume from snapshot
        result = await self._loop.resume_from_snapshot(
            snapshot=snapshot,
            tools=tool_defs if tool_defs else None,
            on_chunk=on_chunk,
            on_progress=on_progress,
        )

        # A-1: resumed deliveries must also pass through the deterministic gate
        # (the snapshot itself is not a trusted source). Reuse the same path as
        # run()/run_goal() so isolation/blocking is enforced consistently.
        verdict = self._apply_gate(result.final_response, result.session)
        if verdict is not None:
            result.gate_verdict = verdict
            result.delivered_content = verdict.delivered_content
            result.reconciliation_report = verdict.reconciliation_report
            result.final_response = verdict.delivered_content

        return result

    @classmethod
    def from_config(cls, path: str) -> "AgentHarness":
        """
        Create an agent from a config file.

        Args:
            path: Path to YAML or JSON config file

        Returns:
            AgentHarness instance
        """
        config = HarnessConfig.from_file(path)
        return cls(config=config)

    @classmethod
    def from_env(cls) -> "AgentHarness":
        """
        Create an agent from environment variables.

        Supported environment variables:
        - OPENAI_API_KEY / ANTHROPIC_API_KEY: API key (优先 OPENAI_API_KEY)
        - HARNESS_MODEL: Model name (default: gpt-4o)
        - HARNESS_PROVIDER: Provider (openai/anthropic/auto)
        - HARNESS_BASE_URL: 自定义 API 端点（支持任意 OpenAI 兼容提供者）
        - HARNESS_MAX_ITERATIONS: Max loop iterations
        - HARNESS_SYSTEM_PROMPT: System prompt
        - HARNESS_MEMORY_DIR: Memory directory
        - HARNESS_SANDBOX_WORKSPACE: Sandbox workspace path

        Returns:
            AgentHarness instance configured from environment

        Example:
            ```python
            import os
            os.environ["OPENAI_API_KEY"] = "your-key"
            os.environ["HARNESS_BASE_URL"] = "https://api.your-provider.com/v1"
            os.environ["HARNESS_MODEL"] = "gpt-4o"

            agent = AgentHarness.from_env()
            ```
        """
        config = HarnessConfig.from_env()
        return cls(config=config)
