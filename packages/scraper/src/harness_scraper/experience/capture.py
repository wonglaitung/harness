"""把 gate 拒绝结果自动沉淀为缺口池记录。"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from pydantic import ValidationError

from harness_scraper.experience.gaps import GapRecord, alias_gap_id, upsert_gaps
from harness_scraper.experience.models import EventDocument, GateReport


def capture_gaps(event_path: Path, report: GateReport, gaps_path: Path) -> list[GapRecord]:
    """只从确定性 gate 的错误码生成缺口；无法判定的目标信号留空待补。"""
    if report.ok:
        return []
    try:
        event = EventDocument.model_validate(json.loads(event_path.read_text(encoding="utf-8")))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValidationError):
        return []

    target = (event.provenance.suggested_signal or "").strip()
    records: list[GapRecord] = []
    if "unknown_signal" in report.errors:
        records.append(
            GapRecord(
                gap_id=alias_gap_id(target, event.signal),
                gap_type="alias_unmapped",
                event_id=event.event_id,
                target_signal=target,
                observed_alias=event.signal,
                detail="gate rejected unknown signal",
            )
        )
    for field in event.unmapped:
        records.append(
            GapRecord(
                gap_id=f"unmapped-{event.event_id}-{field}",
                gap_type="field_unmapped",
                event_id=event.event_id,
                target_signal=target,
                detail=f"field not mapped: {field}",
            )
        )
    for code in report.errors:
        if code.startswith("format_") or code == "unknown_signal":
            continue
        digest = hashlib.sha256(f"gate|{event.event_id}|{code}".encode()).hexdigest()[:12]
        records.append(
            GapRecord(
                gap_id=f"gate-{digest}",
                gap_type="gate_rejection",
                event_id=event.event_id,
                target_signal=target,
                detail=code,
                status="rejected",
            )
        )
    return upsert_gaps(gaps_path, records)
