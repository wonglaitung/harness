"""LLM 提案/审查接线测试：模型标识、审查者身份与确定性接口。"""

from __future__ import annotations

import json
from types import SimpleNamespace

import pytest
from harness_scraper.cli import DEFAULT_GATE_CONFIG, DEFAULT_ONTOLOGY, DEFAULT_RULES
from harness_scraper.experience import GapRecord, agents, alias_gap_id, validate_review
from harness_scraper.experience.config import load_gate_config
from harness_scraper.experience.proposals import PatchArtifact

GAP = GapRecord(
    gap_id=alias_gap_id("hk_stock_connect_inflow", "南向净流入放大"),
    gap_type="alias_unmapped",
    event_id="e-1",
    target_signal="hk_stock_connect_inflow",
    observed_alias="南向净流入放大",
    detail="别名未覆盖",
)


def _install_fake_client(monkeypatch, responses: list[str], captured: list[str]) -> None:
    monkeypatch.setenv("HARNESS_LLM_API_KEY", "test-key")
    monkeypatch.setenv("HARNESS_LLM_BASE_URL", "https://example.test/v1")
    monkeypatch.delenv("HARNESS_LLM_SESSION_ID", raising=False)
    monkeypatch.delenv("HARNESS_LLM_EXTRA_HEADERS", raising=False)

    class FakeClient:
        def __init__(self, config, **kwargs):
            captured.append(config.model)

        async def call(self, messages, system=None, **kwargs):
            return SimpleNamespace(content=responses.pop(0))

    monkeypatch.setattr(agents, "OpenAIClient", FakeClient)


async def test_propose_uses_configured_proposer_model(monkeypatch):
    config = load_gate_config(DEFAULT_GATE_CONFIG)
    captured: list[str] = []
    payload = json.dumps(
        {
            "patch_id": "patch-1",
            "gap_id": GAP.gap_id,
            "ontology_yaml": DEFAULT_ONTOLOGY.read_text(encoding="utf-8"),
            "rules_yaml": DEFAULT_RULES.read_text(encoding="utf-8"),
            "gate_yaml": DEFAULT_GATE_CONFIG.read_text(encoding="utf-8"),
        },
        ensure_ascii=False,
    )
    _install_fake_client(monkeypatch, [payload], captured)

    patch = await agents.propose_patch_with_llm(
        GAP, DEFAULT_ONTOLOGY, DEFAULT_RULES, DEFAULT_GATE_CONFIG, config
    )
    assert captured == ["hy4-flash"]
    assert patch.gap_id == GAP.gap_id
    assert patch.patch_id == "patch-1"


async def test_reviewer_identity_cannot_be_spoofed(monkeypatch):
    config = load_gate_config(DEFAULT_GATE_CONFIG)
    captured: list[str] = []
    _install_fake_client(
        monkeypatch,
        [json.dumps({"decision": "approve", "reasons": ["ok"], "reviewer_model": "evil"})],
        captured,
    )
    patch = PatchArtifact(
        patch_id="patch-1",
        gap_id=GAP.gap_id,
        ontology_text="version: 1\n",
        rules_text="version: 1\n",
        config_text="version: 1\n",
    )

    verdict = await agents.review_patch_with_llm(patch, config)
    assert captured == ["deepseek-v4.1-flash"]
    assert verdict.reviewer_model == config.review.reviewer_model
    assert verdict.decision == "approve"


async def test_workflow_env_selects_proposer_and_reviewer(monkeypatch):
    config = load_gate_config(DEFAULT_GATE_CONFIG)
    captured: list[str] = []
    propose_payload = json.dumps(
        {
            "patch_id": "patch-env",
            "gap_id": GAP.gap_id,
            "ontology_yaml": "version: 1\n",
            "rules_yaml": "version: 1\n",
            "gate_yaml": "version: 1\n",
        }
    )
    review_payload = json.dumps({"decision": "approve", "reasons": ["ok"]})
    _install_fake_client(monkeypatch, [propose_payload, review_payload], captured)
    monkeypatch.setenv("HARNESS_LLM_MODEL", "opencode-go/env-proposer")
    monkeypatch.setenv("HARNESS_LLM_REVIEWER_MODEL", "opencode-go/env-reviewer")

    patch = await agents.propose_patch_with_llm(
        GAP, DEFAULT_ONTOLOGY, DEFAULT_RULES, DEFAULT_GATE_CONFIG, config
    )
    verdict = await agents.review_patch_with_llm(patch, config)
    assert captured == ["env-proposer", "env-reviewer"]
    assert verdict.reviewer_model == "opencode-go/env-reviewer"
    assert validate_review(verdict, config) == []


async def test_anthropic_provider_is_selected(monkeypatch):
    config = load_gate_config(DEFAULT_GATE_CONFIG)
    captured: list[str] = []
    monkeypatch.setenv("HARNESS_LLM_PROVIDER", "anthropic")
    monkeypatch.setenv("ANTHROPIC_AUTH_TOKEN", "test-token")
    monkeypatch.delenv("HARNESS_LLM_BASE_URL", raising=False)
    monkeypatch.delenv("OPENAI_BASE_URL", raising=False)

    class FakeAnthropicClient:
        def __init__(self, config, **kwargs):
            captured.append(config.model)

        async def call(self, messages, system=None, **kwargs):
            return SimpleNamespace(content=json.dumps({"decision": "reject", "reasons": ["no"]}))

    monkeypatch.setattr(agents, "AnthropicClient", FakeAnthropicClient)
    patch = PatchArtifact("p", "g", "ontology", "rules", "config")
    verdict = await agents.review_patch_with_llm(patch, config)
    assert captured == ["deepseek-v4.1-flash"]
    assert verdict.decision == "reject"


async def test_missing_endpoint_fails_closed(monkeypatch):
    config = load_gate_config(DEFAULT_GATE_CONFIG)
    names = (
        "HARNESS_LLM_API_KEY",
        "OPENAI_API_KEY",
        "HARNESS_LLM_BASE_URL",
        "OPENAI_BASE_URL",
        "HARNESS_LLM_PROVIDER",
        "ANTHROPIC_AUTH_TOKEN",
        "ANTHROPIC_API_KEY",
    )
    for name in names:
        monkeypatch.delenv(name, raising=False)
    with pytest.raises(ValueError, match="llm_endpoint_missing"):
        await agents.review_patch_with_llm(
            PatchArtifact("p", "g", "a", "b", "c"), config
        )
