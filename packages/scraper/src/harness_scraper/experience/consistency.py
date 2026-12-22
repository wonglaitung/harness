"""跨模型结构化一致率 S：固定模型集 × 固定样本集 × 固定字段集，措辞不参与比较。"""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass
from datetime import date
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict

from harness_scraper.experience.config import GateConfig, load_gate_config
from harness_scraper.experience.evalsets import is_audit_event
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
    "judgment.abstain_reason",
    "judgment.position_cap",
    "judgment.horizon",
    "links",
    "conflicts",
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


async def run_consistency(
    fixtures_path: Path,
    ontology_path: Path,
    rules_path: Path,
    config_path: Path,
    outputs_path: Path,
    report_path: Path,
) -> dict:
    """按 gate.yaml 冻结夹具 ID 自动跑三模型并落盘输出与 S 报告。"""
    from harness_scraper.experience.agents import _client
    from harness_scraper.experience.assets import directional_grades, load_assets
    from harness_scraper.experience.bundle import asset_version_for
    from harness_scraper.experience.extract import (
        SYSTEM_PROMPT,
        _build_event,
        call_json_array,
    )
    from harness_scraper.experience.fixtures import load_fixtures
    from harness_scraper.experience.injection import build_asset_prompt

    config = load_gate_config(config_path)
    assets = load_assets(ontology_path, rules_path)
    allowed = set(assets.ontology.signals) | set(assets.ontology.alias_index)
    grade_set = directional_grades(assets.ontology)
    asset_prompt, _ = build_asset_prompt(ontology_path, rules_path)
    asset_version = asset_version_for(ontology_path)
    records = {item.fixture_id: item for item in load_fixtures(fixtures_path)}
    samples = []
    for fixture_id in config.metrics.consistency_fixture_ids:
        record = records.get(fixture_id)
        if record is None:
            raise ValueError(f"consistency_fixture_missing: {fixture_id}")
        if not record.expected_pass or record.label is None:
            raise ValueError(f"consistency_fixture_invalid: {fixture_id}")
        if is_audit_event(record.event.event_id, config, include_hash=False):
            raise ValueError(f"consistency_fixture_in_audit: {fixture_id}")
        samples.append(record)

    outputs: list[ModelOutput] = []
    errors: list[str] = []
    for record in samples:
        day = date.fromisoformat(record.event.facts.event_date)
        for model in config.metrics.consistency_models:
            try:
                client = _client(model)
                items = await call_json_array(
                    client,
                    f"fixture_id={record.fixture_id}\n{record.snapshot_text}",
                    f"{SYSTEM_PROMPT}\n{asset_prompt}",
                )
                if not items:
                    raise ValueError("llm_response_empty")
                event = _build_event(
                    items[0],
                    record.snapshot_id,
                    record.snapshot_text,
                    day,
                    record.source_url,
                    model,
                    f"consistency-{record.fixture_id}",
                    allowed,
                    grade_set,
                    assets.ontology.effective_date_signals,
                    asset_version=asset_version,
                    rule_slices=assets.rules.slices,
                    alias_index=assets.ontology.alias_index,
                )
            except Exception as exc:
                errors.append(f"{record.fixture_id}|{model}|{type(exc).__name__}")
                continue
            outputs.append(ModelOutput(model=model, fixture_id=record.fixture_id, event=event))

    outputs_path.parent.mkdir(parents=True, exist_ok=True)
    temp_outputs = outputs_path.with_name(f".{outputs_path.name}.tmp")
    temp_outputs.write_text(
        json.dumps(
            [item.model_dump(mode="json") for item in outputs],
            sort_keys=True,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    os.replace(temp_outputs, outputs_path)
    report = compute_consistency(outputs, config)
    payload = asdict(report)
    payload["errors"] = sorted(errors)
    payload["samples"] = [item.fixture_id for item in samples]
    report_path.parent.mkdir(parents=True, exist_ok=True)
    temp_report = report_path.with_name(f".{report_path.name}.tmp")
    temp_report.write_text(
        json.dumps(payload, sort_keys=True, ensure_ascii=False), encoding="utf-8"
    )
    os.replace(temp_report, report_path)
    return payload
