"""P0.5 测试：冻结配置校验、标签口径复算与评测集隔离。"""

from __future__ import annotations

import json
from datetime import date

import pytest
import yaml
from harness_scraper.cli import DEFAULT_GATE_CONFIG
from harness_scraper.experience import (
    EvalSample,
    PriceCase,
    compute_labels,
    load_gate_config,
    split_eval_sets,
)


def _case(
    event_id: str,
    direction: str,
    entry: float,
    exit: float,
    bench_entry: float = 100.0,
    bench_exit: float = 100.0,
    adjusted: bool = True,
    decision_valid: bool = True,
) -> PriceCase:
    return PriceCase(
        event_id=event_id,
        signal="hk_stock_connect_inflow",
        direction=direction,
        decision_valid=decision_valid,
        adjusted=adjusted,
        as_of=date(2026, 6, 13),
        entry_price=entry,
        exit_price=exit,
        bench_entry=bench_entry,
        bench_exit=bench_exit,
    )


def test_default_config_is_frozen_and_valid():
    config = load_gate_config(DEFAULT_GATE_CONFIG)
    assert abs(sum(config.metrics.weights.values()) - 1.0) < 1e-9
    assert config.review.proposer_model == "opencode-go/hy4-flash"
    assert config.review.reviewer_model == "opencode-go/deepseek-v4.1-flash"
    assert config.review.proposer_model != config.review.reviewer_model
    assert 0 < config.eval_sets.audit_ratio < 1
    assert config.eval_sets.boundary_clear_days >= config.label_spec.horizon_trading_days
    assert len(config.eval_sets.audit_event_ids) == 4


def test_config_rejects_invalid_weights_and_same_reviewer(tmp_path):
    data = yaml.safe_load(DEFAULT_GATE_CONFIG.read_text(encoding="utf-8"))
    data["metrics"]["weights"]["A"] = 0.9
    bad_weights = tmp_path / "bad_weights.yaml"
    bad_weights.write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")
    with pytest.raises(ValueError, match="weights must sum to 1.0"):
        load_gate_config(bad_weights)

    data = yaml.safe_load(DEFAULT_GATE_CONFIG.read_text(encoding="utf-8"))
    data["review"]["reviewer_model"] = data["review"]["proposer_model"]
    same_reviewer = tmp_path / "same_reviewer.yaml"
    same_reviewer.write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")
    with pytest.raises(ValueError, match="must differ"):
        load_gate_config(same_reviewer)


def test_labels_match_manual_calculation():
    config = load_gate_config(DEFAULT_GATE_CONFIG)
    results = {
        item.event_id: item
        for item in compute_labels(
            [
                _case("bull-hit", "看多", 100, 120, bench_exit=110),
                _case("bull-adverse", "看多", 100, 90),
                _case("bear-hit", "看空", 100, 90),
                _case("abstain", "观望", 100, 120),
                _case("no-adjust", "看多", 100, 120, adjusted=False),
                _case("clip", "看多", 100, 200),
            ],
            config,
        )
    }

    assert results["bull-hit"].sample_class == "valid"
    assert results["bull-hit"].hit is True
    assert results["bull-hit"].excess == pytest.approx(0.10)
    assert results["bull-adverse"].adverse is True
    assert results["bear-hit"].hit is True
    assert results["abstain"].sample_class == "abstain"
    assert results["no-adjust"].sample_class == "invalid"
    assert results["no-adjust"].adverse is True
    assert results["no-adjust"].excess == pytest.approx(-0.02)
    assert results["clip"].excess == pytest.approx(0.20)


def test_label_replay_is_deterministic():
    config = load_gate_config(DEFAULT_GATE_CONFIG)
    cases = [_case("b", "看多", 100, 110), _case("a", "看空", 100, 95)]
    payloads = [
        json.dumps(
            [item.model_dump(mode="json") for item in compute_labels(cases, config)],
            sort_keys=True,
        )
        for _ in range(2)
    ]
    assert payloads[0] == payloads[1]


def test_eval_split_isolates_audit_and_boundary(tmp_path):
    data = yaml.safe_load(DEFAULT_GATE_CONFIG.read_text(encoding="utf-8"))
    data["eval_sets"]["audit_ratio"] = 0.000001
    config_path = tmp_path / "gate.yaml"
    config_path.write_text(
        yaml.safe_dump(data, sort_keys=False, allow_unicode=True), encoding="utf-8"
    )
    config = load_gate_config(config_path)
    audit_id = "hk_stock_connect_inflow|00700|2026-06-05|audit"
    samples = [
        EvalSample("train", date(2026, 3, 1), "hk_stock_connect_inflow", "A"),
        EvalSample("validate", date(2026, 5, 1), "hk_stock_connect_inflow", "A"),
        EvalSample("boundary", date(2026, 5, 20), "hk_stock_connect_inflow", "A"),
        EvalSample(audit_id, date(2026, 6, 20), "hk_stock_connect_inflow", "A"),
    ]
    split = split_eval_sets(samples, config)
    assert audit_id in split.audit_ids
    used = set()
    for window in split.windows:
        used.update(window.train_ids)
        used.update(window.validation_ids)
        used.update(window.boundary_excluded_ids)
    assert audit_id not in used
    assert "validate" in split.windows[0].validation_ids
    assert "boundary" not in split.windows[0].validation_ids
    assert "boundary" in split.windows[0].boundary_excluded_ids
    assert "train" in split.windows[0].train_ids
