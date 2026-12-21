"""运行指标、验收摘要与看板章节测试。"""

from __future__ import annotations

import json

from harness_scraper.cli import DEFAULT_GATE_CONFIG
from harness_scraper.experience import GapRecord, upsert_gaps
from harness_scraper.experience.acceptance import summarize_acceptance
from harness_scraper.experience.dashboard import render_dashboard
from harness_scraper.experience.runlog import (
    RunMetric,
    load_run_metrics,
    upsert_run_metric,
)


def test_run_metrics_and_acceptance_summary(tmp_path):
    metrics_path = tmp_path / "run_metrics.jsonl"
    entries = [
        RunMetric(
            run_id="extract-2026-01-05",
            stage="extract",
            date="2026-01-05",
            candidates=3,
            accepted=2,
            rejected=1,
            errors=["event_schema_invalid:ValidationError"],
        ),
        RunMetric(
            run_id="report-2026-01-05",
            stage="report-ingest",
            date="2026-01-05",
            candidates=2,
            accepted=1,
            rejected=1,
            labeled=1,
            errors=["evidence_not_in_snapshot"],
        ),
        RunMetric(
            run_id="label-2026-01-05",
            stage="label-pending",
            date="2026-01-05",
            labeled=1,
            scanned=2,
            promotion_drafts=2,
            promotions_ok=1,
            promotions_failed=1,
        ),
    ]
    for entry in entries:
        upsert_run_metric(metrics_path, entry)
    assert load_run_metrics(metrics_path) == sorted(
        entries, key=lambda item: (item.date, item.stage, item.run_id)
    )
    upsert_run_metric(metrics_path, entries[0])
    assert len(load_run_metrics(metrics_path)) == 3

    stats_path = tmp_path / "stats.json"
    stats_path.write_text(
        json.dumps(
            {
                "signals": [
                    {
                        "sample_count": 1,
                        "valid_count": 1,
                        "abstain_count": 0,
                        "invalid_count": 0,
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    gaps_path = tmp_path / "gaps.jsonl"
    upsert_gaps(
        gaps_path,
        [
            GapRecord(
                gap_id="gap-1",
                gap_type="promotion_error",
                event_id="e-1",
                target_signal="",
                detail="no_paired_samples",
            )
        ],
    )
    summary = summarize_acceptance(metrics_path, stats_path, gaps_path)
    assert summary["ok"] is True
    assert summary["candidates"] == 5
    assert summary["accepted"] == 3
    assert summary["labeled"] == 2
    assert summary["promotions_ok"] == 1
    assert summary["promotions_failed"] == 1
    assert summary["stats_non_empty"] is True
    assert summary["error_counts"]["event_schema_invalid"] == 1
    assert summary["error_counts"]["evidence_not_in_snapshot"] == 1
    assert summary["gap_counts"]["promotion_error/open"] == 1

    dashboard = render_dashboard(
        tmp_path / "ledger.jsonl",
        DEFAULT_GATE_CONFIG,
        gaps_path=gaps_path,
        stats_path=stats_path,
        metrics_path=metrics_path,
    )
    assert "## 运行验收（最近 3 次）" in dashboard
    assert "候选 / 接受：5 / 3" in dashboard
    assert "promotion_error/open" in dashboard
