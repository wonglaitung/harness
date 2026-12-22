"""P2 测试：别名缺口自动提案、独立审查、门槛晋升与版本回退。"""

from __future__ import annotations

import json
from argparse import Namespace
from datetime import date
from pathlib import Path

from harness_scraper.cli import (
    DEFAULT_BUNDLE_ROOT,
    DEFAULT_GATE_CONFIG,
    DEFAULT_ONTOLOGY,
    DEFAULT_RULES,
    cmd_gate_event,
)
from harness_scraper.experience import (
    GapRecord,
    LabelRecord,
    PromotionJob,
    ReviewVerdict,
    alias_gap_id,
    propose_alias_patch,
    rollback,
    run_promotion,
    upsert_gaps,
    validate_event,
)
from harness_scraper.experience.bundle import current_assets
from harness_scraper.experience.promotion import initialize_bundle
from test_experience_gate import _event_fixture, _rewrite

ALIAS = "南向净流入放大"


def _negative(source: Path, target: Path) -> Path:
    target.write_text(source.read_text(encoding="utf-8"), encoding="utf-8")
    _rewrite(
        target,
        lambda data: data["judgment"].update(macro_direction="hike_unended", position_cap=0.9),
    )
    return target


def _baseline_records(event_id: str) -> tuple[list[LabelRecord], list[LabelRecord]]:
    event_ids = [event_id] + [f"s-{index:02d}" for index in range(29)]
    baseline = [
        LabelRecord(
            event_id=item_id,
            signal="hk_stock_connect_inflow",
            source_grade="A",
            as_of=date(2026, 4, 5),
            decision_validity=True,
            sample_class="invalid",
            hit=False,
            adverse=True,
            excess=-0.02,
        )
        for item_id in event_ids
    ]
    recovered = [
        item.model_copy(
            update={"sample_class": "valid", "hit": True, "adverse": False, "excess": 0.07}
        )
        for item in baseline
    ]
    return baseline, recovered


def test_alias_gap_is_proposed_and_promoted(tmp_path):
    event_path, snapshot_dir = _event_fixture(tmp_path)
    _rewrite(event_path, lambda data: data.update(signal=ALIAS))
    before = validate_event(event_path, snapshot_dir, DEFAULT_ONTOLOGY, DEFAULT_RULES, frozenset())
    assert "unknown_signal" in before.errors

    gap = GapRecord(
        gap_id=alias_gap_id("hk_stock_connect_inflow", ALIAS),
        gap_type="alias_unmapped",
        event_id="hkflow|00700|2026-06-13|cls-1",
        target_signal="hk_stock_connect_inflow",
        observed_alias=ALIAS,
        detail="事件使用了本体未覆盖的别名",
    )
    gaps = upsert_gaps(tmp_path / "gaps.jsonl", [gap])
    assert upsert_gaps(tmp_path / "gaps.jsonl", gaps) == gaps

    candidate_dir = tmp_path / "candidate"
    candidate_dir.mkdir()
    patch = propose_alias_patch(gap, DEFAULT_ONTOLOGY, DEFAULT_RULES, DEFAULT_GATE_CONFIG)
    for name, text in (
        ("ontology.yaml", patch.ontology_text),
        ("rules.yaml", patch.rules_text),
        ("gate.yaml", patch.config_text),
    ):
        (candidate_dir / name).write_text(text, encoding="utf-8")
    after = validate_event(
        event_path,
        snapshot_dir,
        candidate_dir / "ontology.yaml",
        candidate_dir / "rules.yaml",
        frozenset(),
    )
    assert after.ok

    negative = _negative(event_path, tmp_path / "negative.json")

    baseline_path = tmp_path / "baseline.jsonl"
    records, recovered = _baseline_records(gap.event_id)
    baseline_path.write_text(
        "\n".join(
            json.dumps(item.model_dump(mode="json"), sort_keys=True, ensure_ascii=False)
            for item in records
        )
        + "\n",
        encoding="utf-8",
    )
    bundle_root = tmp_path / "bundle"
    initialize_bundle(bundle_root, DEFAULT_ONTOLOGY, DEFAULT_RULES, DEFAULT_GATE_CONFIG)

    job = PromotionJob(
        bundle_root=str(bundle_root),
        candidate_dir=str(candidate_dir),
        review=ReviewVerdict(
            patch_id=patch.patch_id,
            reviewer_model="opencode-go/deepseek-v4.1-flash",
            decision="approve",
            reasons=["别名无冲突，负例未被放开"],
        ),
        event=str(event_path),
        negative_events=[str(negative)],
        snapshots=str(snapshot_dir),
        ledger=str(baseline_path),
        baseline=str(baseline_path),
        recovered=recovered,
        consistency=0.9,
        config=str(DEFAULT_GATE_CONFIG),
    )
    report = run_promotion(job, apply=True)
    assert report.ok, report.errors
    assert report.version == 2
    assert (bundle_root / "current").resolve() == (bundle_root / "v" / "000002").resolve()
    assert current_assets(bundle_root)[0].parent.resolve() == (
        bundle_root / "v" / "000002"
    ).resolve()

    rollback(bundle_root, 1)
    assert (bundle_root / "current").resolve() == (bundle_root / "v" / "000001").resolve()


def test_gate_event_reads_pinned_bundle(tmp_path, capsys):
    event_path, snapshot_dir = _event_fixture(tmp_path)
    root = tmp_path / "bundle"
    initialize_bundle(root, DEFAULT_ONTOLOGY, DEFAULT_RULES, DEFAULT_GATE_CONFIG)
    args = Namespace(
        event=str(event_path),
        snapshots=str(snapshot_dir),
        ontology=str(DEFAULT_ONTOLOGY),
        rules=str(DEFAULT_RULES),
        events_dir=str(tmp_path / "output"),
        run_id="pin-1",
        log=str(tmp_path / "events.jsonl"),
        no_log=True,
        json=True,
        bundle_root=str(root),
    )
    assert cmd_gate_event(args) == 0
    assert json.loads(capsys.readouterr().out)["ok"] is True


def test_rejected_review_blocks_promotion(tmp_path):
    event_path, snapshot_dir = _event_fixture(tmp_path)
    candidate_dir = tmp_path / "candidate"
    candidate_dir.mkdir()
    for name, source in (
        ("ontology.yaml", DEFAULT_ONTOLOGY),
        ("rules.yaml", DEFAULT_RULES),
        ("gate.yaml", DEFAULT_GATE_CONFIG),
    ):
        (candidate_dir / name).write_text(source.read_text(encoding="utf-8"), encoding="utf-8")
    records, recovered = _baseline_records(event_path.name)
    ledger = tmp_path / "ledger.jsonl"
    ledger.write_text(
        "\n".join(
            json.dumps(item.model_dump(mode="json"), sort_keys=True, ensure_ascii=False)
            for item in records
        )
        + "\n",
        encoding="utf-8",
    )
    job = PromotionJob(
        bundle_root=str(tmp_path / "bundle"),
        candidate_dir=str(candidate_dir),
        review=ReviewVerdict(
            patch_id="patch-1",
            reviewer_model="opencode-go/hy4-flash",
            decision="approve",
            reasons=["占位"],
        ),
        event=str(event_path),
        negative_events=[],
        snapshots=str(snapshot_dir),
        ledger=str(ledger),
        baseline=str(ledger),
        recovered=recovered,
        consistency=0.9,
        config=str(DEFAULT_GATE_CONFIG),
    )
    report = run_promotion(job, apply=False)
    assert not report.ok
    assert "review_not_independent" in report.errors


def test_runtime_defaults_resolve_to_current_bundle():
    assert current_assets() == (DEFAULT_ONTOLOGY, DEFAULT_RULES, DEFAULT_GATE_CONFIG)
    assert DEFAULT_ONTOLOGY.parent.resolve() == (DEFAULT_BUNDLE_ROOT / "current").resolve()
