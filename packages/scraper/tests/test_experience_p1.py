"""P1 测试：账本幂等、组合指标分母、bootstrap 与审计集只报告。"""

from __future__ import annotations

import json
from argparse import Namespace
from dataclasses import asdict
from datetime import date

from harness_scraper.cli import DEFAULT_GATE_CONFIG, cmd_experience_report, cmd_ledger_apply
from harness_scraper.experience import (
    LabelRecord,
    compute_metrics,
    load_gate_config,
    load_ledger,
    upsert_labels,
)
from harness_scraper.experience.metrics import bootstrap_delta


def _record(
    event_id: str,
    sample_class: str,
    hit: bool = False,
    adverse: bool = False,
    excess: float = 0.0,
    when: date = date(2026, 4, 5),
    signal: str = "hk_stock_connect_inflow",
) -> LabelRecord:
    return LabelRecord(
        event_id=event_id,
        signal=signal,
        source_grade="A",
        as_of=when,
        decision_validity=True,
        sample_class=sample_class,
        hit=hit,
        adverse=adverse,
        excess=excess,
    )


def _case(event_id: str, when: date, direction: str = "看多") -> dict:
    return {
        "event_id": event_id,
        "signal": "hk_stock_connect_inflow",
        "direction": direction,
        "decision_valid": True,
        "adjusted": True,
        "as_of": when.isoformat(),
        "entry_price": 100.0,
        "exit_price": 110.0,
        "bench_entry": 100.0,
        "bench_exit": 100.0,
    }


def test_ledger_upsert_is_idempotent(tmp_path):
    ledger = tmp_path / "ledger.jsonl"
    records = [
        _record("b", "valid", True, False, 0.05),
        _record("a", "invalid", False, True, -0.02),
    ]
    upsert_labels(ledger, records)
    first = ledger.read_text(encoding="utf-8")
    upsert_labels(ledger, records)
    assert ledger.read_text(encoding="utf-8") == first
    assert [item.event_id for item in load_ledger(ledger)] == ["a", "b"]


def test_metrics_share_directional_denominator():
    config = load_gate_config(DEFAULT_GATE_CONFIG)
    records = [
        _record("a", "valid", True, False, 0.05),
        _record("b", "valid", False, True, -0.09),
        _record("c", "abstain"),
        _record("d", "invalid", False, True, -0.02),
    ]
    report = compute_metrics(records, config, candidates=5, consistency=0.9)
    assert report.counts.directional == 3
    assert report.counts.hits == 1
    assert report.counts.adverses == 2
    assert report.A == 1 / 3
    assert report.F == 2 / 3
    assert report.coverage == 2 / 5
    assert report.completeness == 4 / 5
    assert report.invalid_rate == 1 / 3
    assert report.score is not None


def test_bootstrap_delta_is_deterministic():
    config = load_gate_config(DEFAULT_GATE_CONFIG)
    baseline = [
        _record("a", "valid", True, False, 0.01),
        _record("b", "valid", False, True, -0.01),
    ]
    candidate = [
        _record("a", "valid", True, False, 0.05),
        _record("b", "valid", False, True, -0.01),
    ]
    first = bootstrap_delta(candidate, baseline, config, 0.9, 0.9)
    second = bootstrap_delta(candidate, baseline, config, 0.9, 0.9)
    assert asdict(first) == asdict(second)
    assert first.lower <= first.upper
    assert first.samples == config.metrics.bootstrap_samples


def test_cli_report_excludes_audit_set(tmp_path, capsys):
    ledger = tmp_path / "ledger.jsonl"
    cases = tmp_path / "cases.json"
    audit_id = "hk_stock_connect_inflow|00700|2026-06-05|audit"
    cases.write_text(
        json.dumps([
            _case("train-1", date(2026, 4, 5)),
            _case(audit_id, date(2026, 6, 20)),
        ]),
        encoding="utf-8",
    )
    apply_args = Namespace(
        cases=str(cases),
        ledger=str(ledger),
        config=str(DEFAULT_GATE_CONFIG),
    )
    assert cmd_ledger_apply(apply_args) == 0
    capsys.readouterr()

    report_args = Namespace(
        ledger=str(ledger),
        candidates=None,
        baseline=None,
        consistency=0.9,
        consistency_file=None,
        baseline_consistency=None,
        config=str(DEFAULT_GATE_CONFIG),
    )
    assert cmd_experience_report(report_args) == 0
    report = json.loads(capsys.readouterr().out)

    assert report["audit"]["event_ids"] == [audit_id]
    assert report["counts"]["valid"] == 1
    assert report["counts"]["candidates"] == 1
    assert report["counts"]["directional"] == 1
    expected = {
        "valid",
        "abstain",
        "invalid",
        "candidates",
        "directional",
        "hits",
        "adverses",
    }
    assert expected <= set(report["counts"])
