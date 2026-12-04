"""Per-tool timeout override in `ToolExecutor`."""

from __future__ import annotations

import asyncio
import time

import pytest

from harness.tools.base import Tool, ToolContext
from harness.tools.executor import ExecutorConfig, ToolExecutor
from harness.tools.permissions import PermissionSet
from harness.tools.registry import ToolRegistry
from harness.types import ToolCall, ToolResult


class _SlowTool(Tool):
    def __init__(self, tool_timeout: float | None, *, delay: float = 1.0) -> None:
        self.timeout = tool_timeout
        self.delay = delay

    @property
    def name(self) -> str:
        return "slow"

    @property
    def description(self) -> str:
        return "slow"

    async def execute(self, arguments, context) -> ToolResult:
        await asyncio.sleep(self.delay)
        return ToolResult(tool_call_id="", success=True, content="ok")


def _context() -> ToolContext:
    return ToolContext(
        session_id="s",
        working_directory=".",
        permissions=PermissionSet.full_access(),
    )


def _executor(
    tool_timeout: float | None,
    *,
    config_timeout: float,
    delay: float = 1.0,
) -> ToolExecutor:
    registry = ToolRegistry()
    registry.register(_SlowTool(tool_timeout, delay=delay))
    return ToolExecutor(registry, ExecutorConfig(timeout=config_timeout))


async def _run(executor: ToolExecutor) -> ToolResult:
    return await executor.execute(
        ToolCall(id="1", name="slow", arguments={}), _context()
    )


@pytest.mark.asyncio
async def test_per_tool_timeout_overrides_executor_default():
    executor = _executor(0.05, config_timeout=10.0)

    started = time.monotonic()
    result = await _run(executor)

    assert result.success is False
    assert "timed out after 0.05s" in (result.error or "")
    assert "failed" not in (result.error or "")
    assert time.monotonic() - started < 2


@pytest.mark.asyncio
async def test_executor_default_timeout_applies_without_override():
    executor = _executor(None, config_timeout=0.05)

    result = await _run(executor)

    assert result.success is False
    assert "timed out after 0.05s" in (result.error or "")


@pytest.mark.asyncio
async def test_per_tool_timeout_can_exceed_executor_default():
    executor = _executor(1.0, config_timeout=0.05, delay=0.1)

    result = await _run(executor)

    assert result.success is True


def _loop(executor: ToolExecutor, timeout: float):
    from unittest.mock import MagicMock

    from harness.core.agent_loop import AgentLoop, LoopConfig

    return AgentLoop(
        llm_client=MagicMock(),
        tool_executor=executor,
        context_builder=MagicMock(),
        session_manager=MagicMock(),
        config=LoopConfig(
            timeout_per_tool=timeout,
            enable_parallel_tools=False,
            enable_circuit_breaker=False,
            enable_cost_control=False,
            enable_offload=False,
            enable_step_budget=False,
            enable_progress=False,
        ),
    )


@pytest.mark.asyncio
async def test_loop_does_not_override_per_tool_timeout():
    """Loop-level timeout must not cancel a longer per-tool timeout."""
    from harness.types import Session

    executor = _executor(0.5, config_timeout=0.01, delay=0.2)
    loop = _loop(executor, timeout=0.01)

    results = await loop._execute_tools(
        [ToolCall(id="1", name="slow", arguments={})], Session(id="s")
    )

    assert len(results) == 1
    assert results[0].success is True


@pytest.mark.asyncio
async def test_loop_still_reports_executor_timeout():
    from harness.types import Session

    executor = _executor(None, config_timeout=0.05)
    loop = _loop(executor, timeout=30.0)

    results = await loop._execute_tools(
        [ToolCall(id="1", name="slow", arguments={})], Session(id="s")
    )

    assert results[0].success is False
    assert "timed out after 0.05s" in (results[0].error or "")
