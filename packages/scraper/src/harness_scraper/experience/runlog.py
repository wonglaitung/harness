"""运行指标记录：每次 extract / report-ingest / label-pending 写一条，供验收与看板读取。"""

from __future__ import annotations

import json
import os
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field


class RunMetric(BaseModel):
    model_config = ConfigDict(extra="forbid")

    run_id: str = Field(min_length=1)
    stage: str
    date: str
    candidates: int = 0
    accepted: int = 0
    rejected: int = 0
    labeled: int = 0
    scanned: int = 0
    failed: int = 0
    promotion_drafts: int = 0
    promotions_ok: int = 0
    promotions_failed: int = 0
    errors: list[str] = Field(default_factory=list)


def load_run_metrics(path: Path) -> list[RunMetric]:
    if not path.exists():
        return []
    records = [
        RunMetric.model_validate(json.loads(line))
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    return sorted(records, key=lambda item: (item.date, item.stage, item.run_id))


def upsert_run_metric(path: Path, metric: RunMetric) -> list[RunMetric]:
    merged = {
        (item.stage, item.run_id): item for item in load_run_metrics(path)
    }
    merged[(metric.stage, metric.run_id)] = metric
    result = sorted(
        merged.values(), key=lambda item: (item.date, item.stage, item.run_id)
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = path.with_name(f".{path.name}.tmp")
    temp_path.write_text(
        "\n".join(
            json.dumps(item.model_dump(mode="json"), sort_keys=True, ensure_ascii=False)
            for item in result
        )
        + ("\n" if result else ""),
        encoding="utf-8",
    )
    os.replace(temp_path, path)
    return result
