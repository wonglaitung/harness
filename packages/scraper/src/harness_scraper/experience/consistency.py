"""跨模型结构化一致率 S：固定模型集 × 固定样本集 × 固定字段集，措辞不参与比较。"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel, ConfigDict

from harness_scraper.experience.config import GateConfig
from harness_scraper.experience.models import EventDocument

FIELDS = (
    "signal",
    "subject.type",
    "subject.code",
    "facts.event_date",
    "facts.effective_date",
    "facts.amount",
    "facts.unit",
    "facts.source_grade",
    "facts.source_url",
    "facts.as_of",
    "judgment.direction",
    "judgment.position_cap",
    "judgment.horizon",
    "links",
)


class ModelOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    model: str
    fixture_id: str
    event: EventDocument


@dataclass(frozen=True)
class ConsistencyReport:
    S: float
    fixtures: int
    matched: int
    mismatches: list[str]
    missing: list[str]


def _field(event: EventDocument, path: str) -> Any:
    value: Any = event
    for part in path.split("."):
        value = getattr(value, part)
    return value


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, default=str)


def compute_consistency(outputs: list[ModelOutput], config: GateConfig) -> ConsistencyReport:
    """计算 S；模型缺失、字段分歧或空泛理由都判该样本不一致。"""
    models = list(config.metrics.consistency_models)
    known = set(models)
    for item in outputs:
        if item.model not in known:
            raise ValueError(f"unknown_model: {item.model}")

    grouped: dict[str, dict[str, ModelOutput]] = {}
    for item in outputs:
        grouped.setdefault(item.fixture_id, {})[item.model] = item

    mismatches: list[str] = []
    missing: list[str] = []
    matched = 0
    for fixture_id in sorted(grouped):
        by_model = grouped[fixture_id]
        for model in models:
            if model not in by_model:
                missing.append(f"{fixture_id}|{model}")
        if len(by_model) != len(models):
            continue
        if any(len(item.event.judgment.rationale) < 20 for item in by_model.values()):
            mismatches.append(f"{fixture_id}|rationale")
            continue
        fixture_mismatch = False
        for field in FIELDS:
            values = {_canonical(_field(item.event, field)) for item in by_model.values()}
            if len(values) != 1:
                mismatches.append(f"{fixture_id}|{field}")
                fixture_mismatch = True
        if not fixture_mismatch:
            matched += 1

    fixtures = len(grouped)
    return ConsistencyReport(
        S=matched / fixtures if fixtures else 0.0,
        fixtures=fixtures,
        matched=matched,
        mismatches=sorted(mismatches),
        missing=sorted(missing),
    )
