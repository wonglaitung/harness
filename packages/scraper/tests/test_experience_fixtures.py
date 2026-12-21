"""冻结夹具与评测基线测试：正负例、baseline、晋升夹具模式。"""

from __future__ import annotations

import json

import yaml
from harness_scraper.cli import (
    DEFAULT_FIXTURES,
    DEFAULT_GATE_CONFIG,
    DEFAULT_ONTOLOGY,
    DEFAULT_RULES,
)
from harness_scraper.experience.fixtures import (
    evaluate_fixtures,
    load_fixtures,
    materialize_fixtures,
    write_fixture_baseline,
)
from harness_scraper.experience.promotion import PromotionJob, run_promotion
from harness_scraper.experience.review import ReviewVerdict


def test_fixture_corpus_all_matched_and_baseline_deterministic(tmp_path):
    report = evaluate_fixtures(
        DEFAULT_FIXTURES, DEFAULT_ONTOLOGY, DEFAULT_RULES, DEFAULT_GATE_CONFIG
    )
    assert report.all_matched is True
    assert report.passed == 40
    assert report.failed == 7
    assert len(report.records) == 36
    assert len(report.audit_records) == 4

    baseline = tmp_path / "baseline.json"
    write_fixture_baseline(baseline, DEFAULT_FIXTURES, report)
    first = baseline.read_text(encoding="utf-8")
    write_fixture_baseline(baseline, DEFAULT_FIXTURES, report)
    assert baseline.read_text(encoding="utf-8") == first
    payload = json.loads(first)
    assert payload["all_matched"] is True
    assert payload["fixture_count"] == 47
    assert payload["audit_records"] == 4


def test_audit_fixtures_are_isolated(tmp_path):
    config = yaml.safe_load(DEFAULT_GATE_CONFIG.read_text(encoding="utf-8"))
    config["eval_sets"]["cutoffs"] = ["2026-01-01"]
    config["eval_sets"]["audit_start"] = "2026-01-09"
    config_path = tmp_path / "gate.yaml"
    config_path.write_text(
        yaml.safe_dump(config, sort_keys=False, allow_unicode=True), encoding="utf-8"
    )
    report = evaluate_fixtures(
        DEFAULT_FIXTURES, DEFAULT_ONTOLOGY, DEFAULT_RULES, config_path
    )
    assert report.audit_records
    assert report.records
    eval_ids = {item.event_id for item in report.records}
    audit_ids = {item.event_id for item in report.audit_records}
    assert not eval_ids & audit_ids


def test_promotion_fixture_mode_requires_candidate_to_resolve_golden(tmp_path):
    records = [
        item
        for item in load_fixtures(DEFAULT_FIXTURES)
        if item.expected_pass
        and item.label is not None
        and item.event.signal == "hk_stock_connect_inflow"
        and item.event.facts.event_date < "2026-06-01"
    ]
    record = records[0].model_copy(deep=True)
    record.event.signal = "南向净流入放大"
    record.event.event_id = "alias-gap-fixture"
    record.event.subject.code = "00700"
    fixture_path = tmp_path / "fixture.jsonl"
    fixture_path.write_text(record.model_dump_json() + "\n", encoding="utf-8")

    candidate_dir = tmp_path / "candidate"
    candidate_dir.mkdir()
    ontology = yaml.safe_load(DEFAULT_ONTOLOGY.read_text(encoding="utf-8"))
    ontology["signals"]["hk_stock_connect_inflow"]["aliases"].append("南向净流入放大")
    (candidate_dir / "ontology.yaml").write_text(
        yaml.safe_dump(ontology, sort_keys=False, allow_unicode=True), encoding="utf-8"
    )
    (candidate_dir / "rules.yaml").write_text(
        DEFAULT_RULES.read_text(encoding="utf-8"), encoding="utf-8"
    )
    (candidate_dir / "gate.yaml").write_text(
        DEFAULT_GATE_CONFIG.read_text(encoding="utf-8"), encoding="utf-8"
    )

    loaded = load_fixtures(fixture_path)
    snapshots_dir, events_dir = materialize_fixtures(loaded, tmp_path / "runtime")
    event_path = events_dir / f"{loaded[0].fixture_id}.json"
    job = PromotionJob(
        bundle_root=str(tmp_path / "bundle"),
        candidate_dir=str(candidate_dir),
        review=ReviewVerdict(
            patch_id="p1",
            reviewer_model="opencode-go/deepseek-v4.1-flash",
            decision="approve",
            reasons=["别名无冲突"],
        ),
        event=str(event_path),
        negative_events=[],
        snapshots=str(snapshots_dir),
        ledger=str(tmp_path / "ledger.jsonl"),
        baseline=str(tmp_path / "baseline.jsonl"),
        recovered=[],
        consistency=0.9,
        config=str(DEFAULT_GATE_CONFIG),
        fixtures=str(fixture_path),
        baseline_ontology=str(DEFAULT_ONTOLOGY),
        baseline_rules=str(DEFAULT_RULES),
    )
    report = run_promotion(job, apply=True)
    assert report.ok, report.errors
    assert any(check.id == "FIXTURE_GOLDEN" and check.passed for check in report.checks)
    assert report.version == 1
    version_dir = tmp_path / "bundle" / "v" / "000001"
    assert (version_dir / "fixtures.jsonl").exists()
    assert (tmp_path / "bundle" / "current").resolve() == version_dir.resolve()


def test_audit_degradation_requires_three_consecutive_promotions(tmp_path):
    from harness_scraper.experience.promotion import _record_audit_result

    root = tmp_path / "bundle"
    root.mkdir()
    assert _record_audit_result(root, 2, True, 3) == "degraded"
    assert not (root / "frozen.json").exists()
    assert _record_audit_result(root, 3, True, 3) == "degraded"
    assert not (root / "frozen.json").exists()
    assert _record_audit_result(root, 4, False, 3) == "ok"
    assert not (root / "frozen.json").exists()
    assert _record_audit_result(root, 5, True, 3) == "degraded"
    assert _record_audit_result(root, 6, True, 3) == "degraded"
    assert not (root / "frozen.json").exists()
    assert _record_audit_result(root, 7, True, 3) == "degraded"
    frozen = json.loads((root / "frozen.json").read_text(encoding="utf-8"))
    assert frozen["reason"] == "audit_degraded"
    assert frozen["degraded_streak"] == 3
