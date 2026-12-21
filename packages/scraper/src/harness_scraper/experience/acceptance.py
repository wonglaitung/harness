"""验收摘要：汇总最近运行指标、统计是否非空与缺口分布（只读可观测）。"""

from __future__ import annotations

from collections import Counter
from pathlib import Path

from harness_scraper.experience.gaps import load_gaps
from harness_scraper.experience.runlog import RunMetric, load_run_metrics
from harness_scraper.experience.stats import load_experience_stats


def _recent(records: list[RunMetric], stage: str, limit: int = 3) -> list[RunMetric]:
    stage_records = [item for item in records if item.stage == stage]
    return stage_records[-limit:]


def _error_code(error: str) -> str:
    for code in (
        "event_schema_invalid",
        "evidence_not_in_snapshot",
        "llm_call_failed",
        "llm_response_invalid",
        "llm_timeout",
        "evidence_value_mismatch",
        "source_grade_downgrade",
        "macro_veto",
    ):
        if error.startswith(code):
            return code
    return error.split(":", 1)[0][:40]


def summarize_acceptance(
    metrics_path: Path,
    stats_path: Path | None,
    gaps_path: Path | None,
    limit: int = 3,
) -> dict:
    records = load_run_metrics(metrics_path)
    stages = {
        stage: _recent(records, stage, limit)
        for stage in ("extract", "report-ingest", "label-pending")
    }
    recent = [item for items in stages.values() for item in items]
    errors = Counter(
        _error_code(error) for item in recent for error in item.errors
    )
    accepted = sum(item.accepted for item in recent)
    candidates = sum(item.candidates for item in recent)
    labeled = sum(item.labeled for item in recent)
    promotion_drafts = sum(item.promotion_drafts for item in recent)
    promotions_ok = sum(item.promotions_ok for item in recent)
    promotions_failed = sum(item.promotions_failed for item in recent)

    stats = load_experience_stats(stats_path) if stats_path else None
    signals = stats.get("signals", []) if stats else []
    stats_non_empty = any(
        int(item.get("valid_count", 0)) > 0
        or int(item.get("abstain_count", 0)) > 0
        or int(item.get("invalid_count", 0)) > 0
        for item in signals
    )
    gap_counts = Counter(
        f"{item.gap_type}/{item.status}"
        for item in (load_gaps(gaps_path) if gaps_path else [])
    )
    return {
        "ok": bool(stats_non_empty and accepted > 0),
        "recent_runs": len(recent),
        "candidates": candidates,
        "accepted": accepted,
        "labeled": labeled,
        "promotion_drafts": promotion_drafts,
        "promotions_ok": promotions_ok,
        "promotions_failed": promotions_failed,
        "error_counts": dict(sorted(errors.items())),
        "stats_non_empty": stats_non_empty,
        "signals": len(signals),
        "gap_counts": dict(sorted(gap_counts.items())),
        "stages": {
            stage: [
                {
                    "run_id": item.run_id,
                    "date": item.date,
                    "candidates": item.candidates,
                    "accepted": item.accepted,
                    "labeled": item.labeled,
                    "errors": item.errors,
                }
                for item in items
            ]
            for stage, items in stages.items()
        },
    }
