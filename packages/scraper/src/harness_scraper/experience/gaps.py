"""缺口池：以业务键派生的幂等缺口记录，供自动提案消费。"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

MAX_GAP_ATTEMPTS = 2


class GapRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    gap_id: str = Field(min_length=1)
    gap_type: str
    event_id: str
    target_signal: str
    observed_alias: str | None = None
    detail: str
    status: Literal["open", "resolved", "rejected"] = "open"
    attempts: int = Field(default=0, ge=0)
    last_error: str | None = None
    resolved_version: int | None = None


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
    for item in records:
        existing = merged.get(item.gap_id)
        if existing is not None and existing.status != "open" and item.status == "open":
            continue
        merged[item.gap_id] = item
    return _write_gaps(path, list(merged.values()))


def _write_gaps(path: Path, records: list[GapRecord]) -> list[GapRecord]:
    result = sorted(records, key=lambda item: item.gap_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = path.with_name(f".{path.name}.tmp")
    lines = [
        json.dumps(item.model_dump(mode="json"), sort_keys=True, ensure_ascii=False)
        for item in result
    ]
    temp_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    os.replace(temp_path, path)
    return result


def mark_gap_resolved(path: Path, gap_id: str, version: int) -> GapRecord | None:
    records = load_gaps(path)
    for index, item in enumerate(records):
        if item.gap_id != gap_id:
            continue
        updated = item.model_copy(
            update={"status": "resolved", "resolved_version": version, "last_error": None}
        )
        records[index] = updated
        _write_gaps(path, records)
        return updated
    return None


def record_gap_failure(
    path: Path, gap_id: str, detail: str, max_attempts: int = MAX_GAP_ATTEMPTS
) -> GapRecord | None:
    records = load_gaps(path)
    for index, item in enumerate(records):
        if item.gap_id != gap_id:
            continue
        attempts = item.attempts + 1
        updated = item.model_copy(
            update={
                "attempts": attempts,
                "last_error": detail[:200],
                "status": "rejected" if attempts >= max_attempts else "open",
            }
        )
        records[index] = updated
        _write_gaps(path, records)
        return updated
    return None
