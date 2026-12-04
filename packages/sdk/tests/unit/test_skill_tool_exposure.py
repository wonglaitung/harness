"""Model-visible tools follow the skills injected for the turn."""

from __future__ import annotations

import logging
from pathlib import Path

import pytest

from harness.sdk.config import HarnessConfig
from harness.sdk.harness import AgentHarness
from harness.skills.base import Skill, SkillTools, SkillTrigger
from harness.tools.builtins import BashTool, ReadTool, WriteTool


@pytest.fixture(autouse=True)
def _isolate_default_skills(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from harness.skills import loader

    skills_dir = tmp_path / "skills"
    skills_dir.mkdir()
    monkeypatch.setattr(loader, "DEFAULT_SKILL_PATHS", [skills_dir])


def _harness() -> AgentHarness:
    return AgentHarness(
        config=HarnessConfig(api_key="test-key", model="mock-model"),
        llm_client=object(),
        tools=[ReadTool(), WriteTool(), BashTool()],
    )


def _skill(
    name: str,
    *,
    allowed: list[str] | None = None,
    restricted: list[str] | None = None,
    keywords: list[str] | None = None,
    default_permission: str = "allow",
) -> Skill:
    return Skill(
        name=name,
        description=name,
        content="body",
        triggers=SkillTrigger(keywords=keywords or []),
        tools=SkillTools(
            allowed=allowed or [],
            restricted=restricted or [],
            default_permission=default_permission,
        ),
    )


def _names(harness: AgentHarness, prompt: str | None = None) -> list[str]:
    return [tool.name for tool in harness._tool_definitions(prompt)]


def test_no_skills_exposes_all_tools() -> None:
    harness = _harness()

    assert _names(harness) == ["read", "write", "bash"]


def test_active_skill_filters_tools() -> None:
    harness = _harness()
    harness._skill_registry.register(_skill("review", allowed=["read"]))
    harness._skill_registry.activate("review")

    assert _names(harness) == ["read"]


def test_matched_skill_filters_before_explicit_activation() -> None:
    harness = _harness()
    harness._skill_registry.register(
        _skill("review", allowed=["read"], keywords=["review"])
    )

    assert _names(harness, "please review this") == ["read"]
    assert _names(harness, "hello") == ["read", "write", "bash"]


def test_multiple_skills_intersect() -> None:
    harness = _harness()
    harness._skill_registry.register(_skill("reader", allowed=["read", "write"]))
    harness._skill_registry.register(_skill("readonly", allowed=["read"]))
    harness._skill_registry.activate("reader")
    harness._skill_registry.activate("readonly")

    assert _names(harness) == ["read"]


def test_empty_intersection_falls_back_to_all(
    caplog: pytest.LogCaptureFixture,
) -> None:
    harness = _harness()
    harness._skill_registry.register(_skill("reader", allowed=["read"]))
    harness._skill_registry.register(_skill("runner", allowed=["bash"]))
    harness._skill_registry.activate("reader")
    harness._skill_registry.activate("runner")

    with caplog.at_level(logging.WARNING):
        names = _names(harness)

    assert names == ["read", "write", "bash"]
    assert "excluded all" in caplog.text


def test_skill_cap_matches_injected_selection() -> None:
    harness = _harness()
    harness._skill_injector.config.max_skills_per_prompt = 2
    harness._skill_registry.register(
        _skill("a", allowed=["read"], keywords=["x"])
    )
    harness._skill_registry.register(
        _skill("b", allowed=["read", "write"], keywords=["x"])
    )
    harness._skill_registry.register(
        _skill("c", allowed=["bash"], keywords=["x"])
    )

    selected = [
        skill.name for skill in harness._skill_injector.select_skills("x")
    ]

    # The third skill must not narrow the visible set: injection caps at 2.
    assert selected == ["a", "b"]
    assert _names(harness, "x") == ["read"]


def test_restricted_only_skill_hides_listed_tool() -> None:
    harness = _harness()
    harness._skill_registry.register(_skill("safe", restricted=["bash"]))
    harness._skill_registry.activate("safe")

    assert _names(harness) == ["read", "write"]
