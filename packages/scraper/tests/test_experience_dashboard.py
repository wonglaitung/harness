"""静态看板测试：只读汇总、确定性输出、审计集只报告。"""

from __future__ import annotations

import json
from argparse import Namespace
from datetime import date
from pathlib import Path

from harness_scraper.cli import (
    DEFAULT_GATE_CONFIG,
    DEFAULT_ONTOLOGY,
    DEFAULT_RULES,
    cmd_dashboard,
)
from harness_scraper.experience import LabelRecord, render_dashboard
from harness_scraper.experience.promotion import initialize_bundle


def _record(event_id: str, when: date) -> LabelRecord:
    return LabelRecord(
        event_id=event_id,
        signal="hk_stock_connect_inflow",
        source_grade="A",
        as_of=when,
        decision_validity=True,
        sample_class="valid",
        hit=True,
        adverse=False,
        excess=0.03,
    )


def _fixtures(tmp_path: Path) -> tuple[Path, Path, Path, Path, Path]:
    ledger = tmp_path / "ledger.jsonl"
    rows = [_record("a", date(2026, 4, 5)), _record("audit-1", date(2026, 6, 20))]
    ledger.write_text(
        "\n".join(json.dumps(item.model_dump(mode="json"), sort_keys=True) for item in rows) + "\n",
        encoding="utf-8",
    )
    consistency = tmp_path / "consistency.json"
    consistency.write_text(
        json.dumps({"S": 1.0, "fixtures": 1, "matched": 1, "mismatches": [], "missing": []}),
        encoding="utf-8",
    )
    gate_log = tmp_path / "events.jsonl"
    event = {"event": "experience.gate", "decision": "reject", "error_codes": ["FACT_SNAPSHOT"]}
    gate_log.write_text(json.dumps(event) + "\n", encoding="utf-8")
    gaps = tmp_path / "gaps.jsonl"
    gaps.write_text(
        json.dumps({
            "gap_id": "gap-1",
            "gap_type": "alias_unmapped",
            "event_id": "a",
            "target_signal": "hk_stock_connect_inflow",
            "detail": "x",
            "status": "open",
        }) + "\n",
        encoding="utf-8",
    )
    bundle = tmp_path / "bundle"
    initialize_bundle(bundle, DEFAULT_ONTOLOGY, DEFAULT_RULES, DEFAULT_GATE_CONFIG)
    return ledger, consistency, gate_log, gaps, bundle


def test_dashboard_is_deterministic_and_reports_audit_separately(tmp_path):
    ledger, consistency, gate_log, gaps, bundle = _fixtures(tmp_path)
    args = {
        "ledger_path": ledger,
        "config_path": DEFAULT_GATE_CONFIG,
        "consistency_path": consistency,
        "gate_log_path": gate_log,
        "gaps_path": gaps,
        "bundle_root": bundle,
    }
    first = render_dashboard(**args)
    assert render_dashboard(**args) == first
    assert "晋升指标（审计集已排除）" in first
    assert "最终审计集（只报告，不参与判定）" in first
    assert "- 事件数：1" in first
    assert "| valid / abstain / invalid | 1 / 0 / 0 |" in first
    assert "- 当前版本：000001" in first


def test_dashboard_cli_writes_markdown(tmp_path, capsys):
    ledger, consistency, gate_log, gaps, bundle = _fixtures(tmp_path)
    out = tmp_path / "DASHBOARD.md"
    args = Namespace(
        ledger=str(ledger),
        consistency=str(consistency),
        gate_log=str(gate_log),
        gaps=str(gaps),
        out=str(out),
        bundle_root=str(bundle),
        config=str(DEFAULT_GATE_CONFIG),
        stats=None,
        metrics=None,
    )
    assert cmd_dashboard(args) == 0
    assert "# 经验飞轮看板" in out.read_text(encoding="utf-8")
    assert json.loads(capsys.readouterr().out)["dashboard"] == str(out)


def test_dashboard_renders_rule_observing_section(tmp_path):
    from harness_scraper.cli import DEFAULT_GATE_CONFIG
    from harness_scraper.experience.dashboard import render_dashboard

    stats = tmp_path / "stats.json"
    stats.write_text(
        json.dumps(
            {
                "input_digest": "x" * 64,
                "signals": [],
                "rules": [
                    {
                        "rule_id": "hkflow_pause_a",
                        "signal": "hk_stock_connect_inflow",
                        "source": "gate",
                        "sample_window": ["2026-06-01", "2026-06-01"],
                        "sample_count": 1,
                        "valid_count": 1,
                        "invalid_count": 0,
                        "abstain_count": 0,
                        "A": 1.0,
                        "F": 0.0,
                        "R": 0.05,
                        "a_ci": [0.2, 1.0],
                        "f_ci": [0.0, 0.8],
                        "parent_a": 0.5,
                        "parent_f": 0.1,
                        "parent_r": 0.02,
                        "shrink_weight": 0.032,
                        "shrunk_a": 0.516,
                        "shrunk_f": 0.097,
                        "shrunk_r": 0.021,
                        "status": "observation",
                    }
                ],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    markdown = render_dashboard(
        ledger_path=tmp_path / "missing-ledger.jsonl",
        config_path=DEFAULT_GATE_CONFIG,
        stats_path=stats,
    )
    assert "规则切片经验（observing，不参与裁决）" in markdown
    assert "hkflow_pause_a" in markdown
    assert "observation" in markdown
