"""经验账本：以 event_id 为幂等键的标签存储，写盘原子且排序确定。"""

from __future__ import annotations

import json
import os
from datetime import date
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from harness_scraper.experience.labels import LabelResult, PriceCase


class DecisionContext(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rule_id: str = Field(min_length=1)
    asset_version: str = Field(min_length=1)
    source_grade: str
    macro_direction: str
    position_cap: float
    direction: str
    abstain: bool
    effective_date_required: bool
    effective_date_present: bool


class LabelRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_id: str = Field(min_length=1)
    signal: str
    source_grade: str
    as_of: date
    decision_validity: bool
    sample_class: Literal["valid", "abstain", "invalid"]
    hit: bool
    adverse: bool
    excess: float
    source: str = "gate"
    context: DecisionContext | None = None


def to_record(case: PriceCase, result: LabelResult) -> LabelRecord:
    """把价格样例与标签合成账本记录。"""
    return LabelRecord(
        event_id=case.event_id,
        signal=case.signal,
        source_grade=case.source_grade,
        as_of=case.as_of,
        decision_validity=result.decision_validity,
        sample_class=result.sample_class,
        hit=result.hit,
        adverse=result.adverse,
        excess=result.excess,
    )


def load_ledger(path: Path) -> list[LabelRecord]:
    """读取账本；文件不存在时返回空列表。"""
    if not path.exists():
        return []
    records = [
        LabelRecord.model_validate(json.loads(line))
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    return sorted(records, key=lambda item: item.event_id)


def serialize_ledger(records: list[LabelRecord]) -> str:
    """按 event_id 排序输出 JSONL，保证重复写入结果一致。"""
    ordered = sorted(records, key=lambda item: item.event_id)
    lines = [
        json.dumps(item.model_dump(mode="json"), sort_keys=True, ensure_ascii=False)
        for item in ordered
    ]
    return "\n".join(lines)


def upsert_labels(path: Path, records: list[LabelRecord]) -> list[LabelRecord]:
    """以 event_id 覆盖写入；重复执行同一批记录不改变账本内容。"""
    merged = {item.event_id: item for item in load_ledger(path)}
    merged.update({item.event_id: item for item in records})
    result = sorted(merged.values(), key=lambda item: item.event_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = path.with_name(f".{path.name}.tmp")
    temp_path.write_text(serialize_ledger(result) + "\n", encoding="utf-8")
    os.replace(temp_path, path)
    return result
