"""结构化 gate 事件日志：只记录 ID、判定与错误码，不记录原文正文。"""

from __future__ import annotations

import json
from pathlib import Path

from harness_scraper.experience.models import GateReport


def emit_gate_event(report: GateReport, run_id: str, event_id: str, output_path: Path) -> None:
    """追加一行 JSON 事件日志；字段固定且排序，便于审计与重放。"""
    record = {
        "event": "experience.gate",
        "run_id": run_id,
        "event_id": event_id,
        "decision": "pass" if report.ok else "reject",
        "error_codes": sorted({item.id for item in report.checks if not item.passed}),
        "check_count": len(report.checks),
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, sort_keys=True, ensure_ascii=False) + "\n")
