"""反馈闭环测试：经验统计生成与晋升任务草稿。"""

from __future__ import annotations

import json
from argparse import Namespace
from dataclasses import asdict
from datetime import date

from harness_scraper import cli as cli_module
from harness_scraper.cli import (
    DEFAULT_FIXTURES,
    DEFAULT_GATE_CONFIG,
    DEFAULT_ONTOLOGY,
    DEFAULT_RULES,
    cmd_label_pending,
)
from harness_scraper.experience import (
    LabelRecord,
    PromotionReport,
    build_promotion_jobs,
    compute_experience,
    load_experience_stats,
    write_experience_stats,
)
from harness_scraper.experience.config import load_gate_config
from harness_scraper.experience.flywheel import FlywheelJob
from harness_scraper.experience.gaps import GapRecord, alias_gap_id, load_gaps, upsert_gaps
from harness_scraper.experience.ledger import DecisionContext, serialize_ledger, upsert_labels

EVENT_ID = "hkflow|00700|2026-06-13|cls-1"


def _record(event_id: str, signal: str, hit: bool = True, adverse: bool = False) -> LabelRecord:
    return LabelRecord(
        event_id=event_id,
        signal=signal,
        source_grade="A",
        as_of=date(2026, 6, 13),
        decision_validity=True,
        sample_class="valid",
        hit=hit,
        adverse=adverse,
        excess=0.05 if hit else -0.02,
    )


def test_experience_stats_respect_sample_threshold(tmp_path):
    config = load_gate_config(DEFAULT_GATE_CONFIG)
    records = [_record(f"s-{i:02d}", "buyback_wave") for i in range(30)]
    records += [_record("short-1", "game_license")]
    report = compute_experience(records, config)
    by_signal = {item.signal: item for item in report.signals}
    assert by_signal["buyback_wave"].status == "verified"
    assert by_signal["buyback_wave"].weight > 0
    assert by_signal["game_license"].status == "observation"
    assert by_signal["game_license"].weight == 0

    path = tmp_path / "stats.json"
    write_experience_stats(path, report)
    write_experience_stats(path, report)
    assert load_experience_stats(path) == json.loads(path.read_text(encoding="utf-8"))
    assert asdict(by_signal["buyback_wave"])["sample_count"] == 30
    assert len(by_signal["buyback_wave"].a_ci) == 2
    assert by_signal["buyback_wave"].invalid_count == 0
    assert len(report.input_digest) == 64


def test_promotion_job_is_drafted_only_for_open_gap_with_new_label(tmp_path):
    from test_experience_gate import _event_fixture

    event_path, _ = _event_fixture(tmp_path)
    events_dir = tmp_path / "output"
    target = events_dir / "2026-06-13" / "stocks"
    target.mkdir(parents=True)
    (target / "event.json").write_text(event_path.read_text(encoding="utf-8"), encoding="utf-8")

    before: list[LabelRecord] = []
    after = upsert_labels(tmp_path / "ledger.jsonl", [_record(EVENT_ID, "hk_stock_connect_inflow")])
    gaps = tmp_path / "gaps.jsonl"
    upsert_gaps(
        gaps,
        [
            GapRecord(
                gap_id=alias_gap_id("hk_stock_connect_inflow", "南向净流入放大"),
                gap_type="alias_unmapped",
                event_id=EVENT_ID,
                target_signal="hk_stock_connect_inflow",
                observed_alias="南向净流入放大",
                detail="x",
            )
        ],
    )
    drafts = build_promotion_jobs(
        before=before,
        after=after,
        new_ids=[EVENT_ID],
        gaps_path=gaps,
        events_dir=events_dir,
        promotions_dir=tmp_path / "promotions",
        config_path=DEFAULT_GATE_CONFIG,
        ontology_path=DEFAULT_ONTOLOGY,
        rules_path=DEFAULT_RULES,
        fixtures_path=DEFAULT_FIXTURES,
        bundle_root=tmp_path / "bundle",
        snapshots_dir=tmp_path / "snapshots",
        today=date(2026, 6, 13),
        consistency=0.0,
    )
    assert len(drafts.jobs) == 1
    job = FlywheelJob.model_validate(json.loads(drafts.jobs[0].read_text(encoding="utf-8")))
    assert job.event == str(target / "event.json")
    assert job.fixtures.endswith("fixtures.jsonl")
    assert job.consistency == 0.0
    assert drafts.baselines[0].exists()
    assert serialize_ledger(before) in drafts.baselines[0].read_text(encoding="utf-8")


def test_promotion_error_is_recorded_in_gap_pool(tmp_path):
    from harness_scraper.cli import _record_promotion_error

    gaps = tmp_path / "gaps.jsonl"
    _record_promotion_error(gaps, "event-1", "no_paired_samples")
    records = load_gaps(gaps)
    assert len(records) == 1
    assert records[0].gap_type == "promotion_error"
    assert records[0].detail == "no_paired_samples"
    assert records[0].status == "rejected"
    _record_promotion_error(gaps, "event-1", "no_paired_samples")
    assert load_gaps(gaps) == records


def test_label_pending_auto_runs_flywheel(tmp_path, monkeypatch, capsys):
    from harness_scraper.experience import prices as prices_module
    from test_experience_gate import _event_fixture

    monkeypatch.setattr(prices_module, "_trading_days_elapsed", lambda *args: 10)
    event_path, snapshot_dir = _event_fixture(tmp_path)
    events_dir = tmp_path / "output"
    target = events_dir / "2026-06-13" / "stocks"
    target.mkdir(parents=True)
    (target / "event.json").write_text(event_path.read_text(encoding="utf-8"), encoding="utf-8")

    gaps = tmp_path / "gaps.jsonl"
    upsert_gaps(
        gaps,
        [
            GapRecord(
                gap_id=alias_gap_id("hk_stock_connect_inflow", "南向净流入放大"),
                gap_type="alias_unmapped",
                event_id=EVENT_ID,
                target_signal="hk_stock_connect_inflow",
                observed_alias="南向净流入放大",
                detail="x",
            )
        ],
    )
    monkeypatch.setattr(prices_module, "fetch_prices", lambda *args: (100.0, 112.0, 1000.0, 1050.0))
    calls = []

    def fake_flywheel(job, apply):
        calls.append((job, apply))
        return PromotionReport(ok=True, version=2, checks=[], errors=[], audit_health="ok")

    monkeypatch.setattr(cli_module, "run_flywheel", fake_flywheel)

    consistency_calls = []

    async def fake_consistency(**kwargs):
        consistency_calls.append(kwargs)
        return {"S": 0.92}

    monkeypatch.setattr(cli_module, "run_consistency", fake_consistency)
    stats_path = tmp_path / "stats.json"
    args = Namespace(
        events_dir=str(events_dir),
        ledger=str(tmp_path / "ledger.jsonl"),
        legacy_ledger=str(tmp_path / "legacy_ledger.jsonl"),
        report_events=str(tmp_path / "report_events"),
        today="2026-07-15",
        bundle_root=None,
        gaps=str(gaps),
        snapshots=str(snapshot_dir),
        promotions=str(tmp_path / "promotions"),
        stats=str(stats_path),
        auto_promote=True,
        config=str(DEFAULT_GATE_CONFIG),
        fixtures=str(DEFAULT_FIXTURES),
        metrics=str(tmp_path / "run_metrics.jsonl"),
        consistency=None,
        consistency_file=None,
    )
    assert cmd_label_pending(args) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["labeled"] == 1
    assert payload["promotion_drafts"] == 1
    assert len(calls) == 1 and calls[0][1] is True
    assert calls[0][0].consistency == 0.92
    assert payload["promotions"][0]["ok"] is True
    assert stats_path.exists()
    closed = load_gaps(gaps)[0]
    assert closed.status == "resolved"
    assert closed.resolved_version == 2
    assert len(consistency_calls) == 1


def test_auto_promote_retries_twice_then_rejects_gap(tmp_path, monkeypatch, capsys):
    gaps = tmp_path / "gaps.jsonl"
    upsert_gaps(
        gaps,
        [
            GapRecord(
                gap_id="alias-retry-gap",
                gap_type="alias_unmapped",
                event_id=EVENT_ID,
                target_signal="hk_stock_connect_inflow",
                observed_alias="南向净流入放大",
                detail="x",
            )
        ],
    )
    job_dir = tmp_path / "promotions" / "2026-07-15" / "event"
    job_dir.mkdir(parents=True)
    job = FlywheelJob(
        gap_id="alias-retry-gap",
        gaps=str(gaps),
        ontology=str(DEFAULT_ONTOLOGY),
        rules=str(DEFAULT_RULES),
        config=str(DEFAULT_GATE_CONFIG),
        candidate_dir=str(job_dir / "candidate"),
        review_out=str(job_dir / "review.json"),
        event="event.json",
        negative_events=[],
        snapshots="snapshots",
        baseline="baseline.jsonl",
        recovered=[],
        bundle_root=str(tmp_path / "bundle"),
        consistency=0.9,
    )
    (job_dir / "job.json").write_text(job.model_dump_json(), encoding="utf-8")
    calls = []

    def failing_flywheel(job, apply):
        calls.append(job.gap_id)
        return PromotionReport(
            ok=False,
            version=None,
            checks=[],
            errors=["no_measurable_improvement"],
            audit_health="not_evaluated",
        )

    monkeypatch.setattr(cli_module, "run_flywheel", failing_flywheel)

    consistency_calls = []

    async def fake_consistency(**kwargs):
        consistency_calls.append(kwargs)
        return {"S": 0.9}

    monkeypatch.setattr(cli_module, "run_consistency", fake_consistency)
    args = Namespace(
        events_dir=str(tmp_path / "events"),
        ledger=str(tmp_path / "ledger.jsonl"),
        legacy_ledger=str(tmp_path / "legacy.jsonl"),
        report_events=str(tmp_path / "report_events"),
        today="2026-07-15",
        bundle_root=None,
        gaps=str(gaps),
        snapshots=str(tmp_path / "snapshots"),
        promotions=str(tmp_path / "promotions"),
        stats=str(tmp_path / "stats.json"),
        auto_promote=True,
        config=str(DEFAULT_GATE_CONFIG),
        fixtures=str(DEFAULT_FIXTURES),
        metrics=str(tmp_path / "run_metrics.jsonl"),
        consistency=None,
        consistency_file=None,
    )
    assert cmd_label_pending(args) == 0
    capsys.readouterr()
    first = load_gaps(gaps)[0]
    assert first.status == "open"
    assert first.attempts == 1
    assert first.last_error == "no_measurable_improvement"

    assert cmd_label_pending(args) == 0
    capsys.readouterr()
    second = load_gaps(gaps)[0]
    assert second.status == "rejected"
    assert second.attempts == 2

    assert cmd_label_pending(args) == 0
    capsys.readouterr()
    assert len(calls) == 2
    assert len(consistency_calls) == 2


def test_rule_observing_stats_shrink_to_parent():
    config = load_gate_config(DEFAULT_GATE_CONFIG)
    context = DecisionContext(
        rule_id="hkflow_pause_a",
        asset_version="v000001",
        source_grade="A",
        macro_direction="pause",
        position_cap=0.3,
        direction="看多",
        abstain=False,
        effective_date_required=False,
        effective_date_present=False,
    )
    slashed = _record("with-context", "hk_stock_connect_inflow", hit=True).model_copy(
        update={"context": context}
    )
    without = _record("no-context", "hk_stock_connect_inflow", hit=False)
    report = compute_experience([slashed, without], config)
    assert len(report.rules) == 1
    rule = report.rules[0]
    assert rule.rule_id == "hkflow_pause_a"
    assert rule.status == "observation"
    assert rule.sample_count == 1
    assert rule.A == 1.0
    assert rule.parent_a == 0.5
    assert 0.5 < rule.shrunk_a < 1.0
    assert 0 < rule.shrink_weight < 1
