"""自动缺口捕获与一键飞轮测试（LLM 调用由假实现替代）。"""

from __future__ import annotations

import json

from harness_scraper.cli import DEFAULT_GATE_CONFIG, DEFAULT_ONTOLOGY, DEFAULT_RULES
from harness_scraper.experience import (
    FlywheelJob,
    ReviewVerdict,
    capture_gaps,
    load_gaps,
    run_flywheel,
    validate_event,
)
from harness_scraper.experience import flywheel as flywheel_module
from harness_scraper.experience.promotion import initialize_bundle
from test_experience_gate import _event_fixture, _rewrite
from test_experience_p2 import _baseline_records, _negative

ALIAS = "南向净流入放大"


def test_gate_rejection_is_captured_idempotently(tmp_path):
    event_path, snapshot_dir = _event_fixture(tmp_path)

    def mutate(data):
        data.update(signal=ALIAS)
        data["provenance"]["suggested_signal"] = "hk_stock_connect_inflow"
        data["unmapped"] = ["amount"]

    _rewrite(event_path, mutate)
    report = validate_event(event_path, snapshot_dir, DEFAULT_ONTOLOGY, DEFAULT_RULES, frozenset())
    assert not report.ok

    gaps_path = tmp_path / "gaps.jsonl"
    first = capture_gaps(event_path, report, gaps_path)
    assert {item.gap_type for item in first} == {"alias_unmapped", "field_unmapped"}
    assert capture_gaps(event_path, report, gaps_path) == first
    assert load_gaps(gaps_path) == first


def test_flywheel_chains_proposal_review_and_promotion(tmp_path, monkeypatch):
    event_path, snapshot_dir = _event_fixture(tmp_path)
    _rewrite(
        event_path,
        lambda data: data.update(signal=ALIAS)
        or data["provenance"].update(suggested_signal="hk_stock_connect_inflow"),
    )
    gaps_path = tmp_path / "gaps.jsonl"
    report = validate_event(event_path, snapshot_dir, DEFAULT_ONTOLOGY, DEFAULT_RULES, frozenset())
    capture_gaps(event_path, report, gaps_path)
    gap = next(item for item in load_gaps(gaps_path) if item.gap_type == "alias_unmapped")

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

    async def fake_propose(gap_record, ontology, rules, config_path, config):
        from harness_scraper.experience.proposals import propose_alias_patch

        return propose_alias_patch(gap_record, ontology, rules, config_path)

    async def fake_review(patch, config):
        return ReviewVerdict(
            patch_id=patch.patch_id,
            reviewer_model=config.review.reviewer_model,
            decision="approve",
            reasons=["别名无冲突"],
        )

    monkeypatch.setattr(flywheel_module, "propose_patch_with_llm", fake_propose)
    monkeypatch.setattr(flywheel_module, "review_patch_with_llm", fake_review)

    job = FlywheelJob(
        gap_id=gap.gap_id,
        gaps=str(gaps_path),
        ontology=str(DEFAULT_ONTOLOGY),
        rules=str(DEFAULT_RULES),
        config=str(DEFAULT_GATE_CONFIG),
        candidate_dir=str(tmp_path / "candidate"),
        review_out=str(tmp_path / "review.json"),
        event=str(event_path),
        negative_events=[str(negative)],
        snapshots=str(snapshot_dir),
        baseline=str(baseline_path),
        recovered=recovered,
        bundle_root=str(bundle_root),
        consistency=0.9,
    )
    result = run_flywheel(job, apply=True)
    assert result.ok, result.errors
    assert result.version == 2
    assert (bundle_root / "current").resolve() == (bundle_root / "v" / "000002").resolve()
    review = json.loads((tmp_path / "review.json").read_text(encoding="utf-8"))
    assert review["decision"] == "approve"
