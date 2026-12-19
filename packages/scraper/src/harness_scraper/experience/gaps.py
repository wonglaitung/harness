"""缺口池：以业务键派生的幂等缺口记录，供自动提案消费。"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class GapRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    gap_id: str = Field(min_length=1)
    gap_type: str
    event_id: str
    target_signal: str
    observed_alias: str | None = None
    detail: str
    status: Literal["open", "resolved", "rejected"] = "open"


def alias_gap_id(target_signal: str, alias: str) -> str:
    digest = hashlib.sha256(f"alias|{target_signal}|{alias}".encode()).hexdigest()[:16]
    return f"alias-{digest}"


def load_gaps(path: Path) -> list[GapRecord]:
    if not path.exists():
        return []
    return sorted(
        (
            GapRecord.model_validate(json.loads(line))
            for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ),
        key=lambda item: item.gap_id,
    )


def upsert_gaps(path: Path, records: list[GapRecord]) -> list[GapRecord]:
    merged = {item.gap_id: item for item in load_gaps(path)}
    merged.update({item.gap_id: item for item in records})
    result = sorted(merged.values(), key=lambda item: item.gap_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = path.with_name(f".{path.name}.tmp")
    lines = [
        json.dumps(item.model_dump(mode="json"), sort_keys=True, ensure_ascii=False)
        for item in result
    ]
    temp_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    os.replace(temp_path, path)
    return result
