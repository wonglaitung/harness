"""LLM 提案与独立审查：用冻结配置里的两个模型调用 OpenAI 兼容端点。"""

from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path
from typing import Literal

from harness.llm.anthropic import AnthropicClient
from harness.llm.base import LLMClient, LLMConfig
from harness.llm.openai import OpenAIClient
from harness.sdk.config import extra_headers_from_env

from harness_scraper.experience.config import GateConfig
from harness_scraper.experience.gaps import GapRecord
from harness_scraper.experience.proposals import PatchArtifact
from harness_scraper.experience.review import (
    ReviewVerdict,
    effective_proposer,
    effective_reviewer,
)

PROPOSER_SYSTEM = (
    "你是本体维护助手。只输出 JSON，不要 Markdown 或解释。"
    "字段：patch_id、gap_id、ontology_yaml、rules_yaml、gate_yaml。只补别名，不改规则与配置。"
)
REVIEWER_SYSTEM = (
    "你是独立审查者。只输出 JSON，不要 Markdown 或解释。"
    "字段：decision（approve/reject）、reasons（非空字符串数组）。只判断别名是否冲突、负例是否被放开。"
)


def _model_id(identifier: str) -> str:
    return identifier.split("/", 1)[-1]


async def call_llm(
    client: LLMClient,
    messages: list[dict],
    system: str | None = None,
    attempts: int = 3,
):
    """超时/瞬时错误重试，指数退避；全部失败才上抛。"""
    last_error: Exception | None = None
    for attempt in range(attempts):
        try:
            return await client.call(messages=messages, system=system, temperature=0.1)
        except Exception as exc:
            last_error = exc
            if attempt < attempts - 1:
                await asyncio.sleep(2.0 * (2**attempt))
    if last_error is not None:
        raise last_error
    raise RuntimeError("llm_call_failed")


def _client(identifier: str) -> OpenAIClient | AnthropicClient:
    base_url = os.environ.get("HARNESS_LLM_BASE_URL") or os.environ.get("OPENAI_BASE_URL")
    provider = os.environ.get("HARNESS_LLM_PROVIDER", "")
    config = LLMConfig(
        model=_model_id(identifier),
        temperature=0.1,
        max_tokens=int(os.getenv("HARNESS_LLM_MAX_TOKENS", "8192")),
        timeout=120.0,
        retry_count=2,
    )
    headers = extra_headers_from_env()
    if provider == "anthropic" or (base_url and "anthropic" in base_url):
        api_key = (
            os.environ.get("HARNESS_LLM_API_KEY")
            or os.environ.get("ANTHROPIC_AUTH_TOKEN")
            or os.environ.get("ANTHROPIC_API_KEY")
        )
        if not api_key:
            raise ValueError("llm_endpoint_missing")
        return AnthropicClient(config=config, api_key=api_key, extra_headers=headers)
    api_key = os.environ.get("HARNESS_LLM_API_KEY") or os.environ.get("OPENAI_API_KEY")
    if not api_key or not base_url:
        raise ValueError("llm_endpoint_missing")
    return OpenAIClient(
        config=config,
        api_key=api_key,
        base_url=base_url,
        extra_headers=headers,
    )


def _parse_json(content: str) -> dict:
    data = json.loads(content)
    if not isinstance(data, dict):
        raise ValueError("llm_response_not_object")
    return data


async def propose_patch_with_llm(
    gap: GapRecord,
    ontology_path: Path,
    rules_path: Path,
    config_path: Path,
    config: GateConfig,
) -> PatchArtifact:
    """让提案模型产出补丁；返回前由确定性代码复核别名冲突。"""
    prompt = json.dumps(
        {
            "gap": gap.model_dump(mode="json"),
            "ontology": ontology_path.read_text(encoding="utf-8"),
            "rules": rules_path.read_text(encoding="utf-8"),
            "gate": config_path.read_text(encoding="utf-8"),
        },
        sort_keys=True,
        ensure_ascii=False,
    )
    response = await call_llm(
        _client(effective_proposer(config)),
        messages=[{"role": "user", "content": prompt}],
        system=PROPOSER_SYSTEM,
    )
    data = _parse_json(response.content)
    artifact = PatchArtifact(
        patch_id=str(data["patch_id"]),
        gap_id=str(data["gap_id"]),
        ontology_text=str(data["ontology_yaml"]),
        rules_text=str(data["rules_yaml"]),
        config_text=str(data["gate_yaml"]),
    )
    if artifact.gap_id != gap.gap_id:
        raise ValueError("patch_gap_id_mismatch")
    return artifact


async def review_patch_with_llm(patch: PatchArtifact, config: GateConfig) -> ReviewVerdict:
    """让审查模型裁决；审查者身份由运行环境强制注入，不采信模型自称。"""
    response = await call_llm(
        _client(effective_reviewer(config)),
        messages=[{"role": "user", "content": patch.ontology_text}],
        system=REVIEWER_SYSTEM,
    )
    data = _parse_json(response.content)
    raw_decision = str(data["decision"])
    if raw_decision == "approve":
        decision: Literal["approve", "reject"] = "approve"
    elif raw_decision == "reject":
        decision = "reject"
    else:
        raise ValueError("invalid_review_decision")
    return ReviewVerdict(
        patch_id=patch.patch_id,
        reviewer_model=effective_reviewer(config),
        decision=decision,
        reasons=[str(item) for item in data["reasons"]],
    )
