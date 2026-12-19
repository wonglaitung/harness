"""反馈闭环测试：经验统计生成与晋升任务草稿。"""

from __future__ import annotations

import json
from dataclasses import asdict
from datetime import date

from harness_scraper.cli import DEFAULT_GATE_CONFIG, DEFAULT_ONTOLOGY, DEFAULT_RULES
from harness_scraper.experience import (
    LabelRecord,
    build_promotion_jobs,
    compute_experience,
    load_experience_stats,
    write_experience_stats,
)
from harness_scraper.experience.config import load_gate_config
from harness_scraper.experience.flywheel import FlywheelJob
from harness_scraper.experience.gaps import GapRecord, alias_gap_id, upsert_gaps
from harness_scraper.experience.ledger import serialize_ledger, upsert_labels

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
        bundle_root=tmp_path / "bundle",
        snapshots_dir=tmp_path / "snapshots",
        today=date(2026, 6, 13),
    )
    assert len(drafts.jobs) == 1
    job = FlywheelJob.model_validate(json.loads(drafts.jobs[0].read_text(encoding="utf-8")))
    assert job.event == str(target / "event.json")
    assert drafts.baselines[0].exists()
    assert serialize_ledger(before) in drafts.baselines[0].read_text(encoding="utf-8")
