"""P1 指标：三分样本计数、组合指标与配对 bootstrap 置信区间。"""

from __future__ import annotations

import random
from dataclasses import dataclass

from harness_scraper.experience.config import GateConfig
from harness_scraper.experience.ledger import LabelRecord

_ABSTAIN = "abstain"


@dataclass(frozen=True)
class MetricCounts:
    valid: int
    abstain: int
    invalid: int
    candidates: int
    directional: int
    hits: int
    adverses: int
    excess_sum: float


@dataclass(frozen=True)
class MetricReport:
    counts: MetricCounts
    coverage: float
    completeness: float
    abstention: float
    invalid_rate: float
    A: float
    F: float
    R: float
    mix_drift: float
    score: float | None


@dataclass(frozen=True)
class BootstrapCI:
    lower: float
    upper: float
    samples: int


def _ratio(numerator: int | float, denominator: int | float) -> float:
    return numerator / denominator if denominator else 0.0


def _mix_distribution(records: list[LabelRecord]) -> dict[tuple[str, str], float]:
    totals: dict[tuple[str, str], int] = {}
    for item in records:
        key = (item.signal, item.source_grade)
        totals[key] = totals.get(key, 0) + 1
    count = len(records)
    return {key: value / count for key, value in totals.items()} if count else {}


def compute_metrics(
    records: list[LabelRecord],
    config: GateConfig,
    candidates: int | None = None,
    consistency: float | None = None,
    baseline_records: list[LabelRecord] | None = None,
) -> MetricReport:
    """从账本计算可复算指标；候选集计数缺失时按已标注样本数处理。"""
    valid = [item for item in records if item.sample_class == "valid"]
    abstain = [item for item in records if item.sample_class == _ABSTAIN]
    invalid = [item for item in records if item.sample_class == "invalid"]
    directional = valid + invalid
    total = candidates if candidates is not None else len(records)
    counts = MetricCounts(
        valid=len(valid),
        abstain=len(abstain),
        invalid=len(invalid),
        candidates=total,
        directional=len(directional),
        hits=sum(1 for item in directional if item.hit),
        adverses=sum(1 for item in directional if item.adverse),
        excess_sum=sum(item.excess for item in directional),
    )
    a = _ratio(counts.hits, counts.directional)
    f = _ratio(counts.adverses, counts.directional)
    r = _ratio(counts.excess_sum, counts.directional)

    score = None
    if consistency is not None:
        weights = config.metrics.weights
        clip = config.label_spec.thresholds.excess_clip
        normalized = max(-1.0, min(1.0, r / clip))
        score = (
            weights["A"] * a
            + weights["R"] * normalized
            + weights["S"] * consistency
            - weights["F"] * f
        )

    current_mix = _mix_distribution(records)
    baseline_mix = _mix_distribution(baseline_records) if baseline_records else {}
    keys = set(current_mix) | set(baseline_mix)
    drift = sum(abs(current_mix.get(key, 0.0) - baseline_mix.get(key, 0.0)) for key in keys)

    return MetricReport(
        counts=counts,
        coverage=_ratio(counts.valid, counts.candidates),
        completeness=_ratio(len(records), counts.candidates),
        abstention=_ratio(counts.abstain, counts.candidates),
        invalid_rate=_ratio(counts.invalid, counts.directional),
        A=a,
        F=f,
        R=r,
        mix_drift=drift,
        score=score,
    )


def _percentile(values: list[float], fraction: float) -> float:
    ordered = sorted(values)
    position = (len(ordered) - 1) * fraction
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    weight = position - lower
    return ordered[lower] * (1 - weight) + ordered[upper] * weight


def bootstrap_delta(
    candidate: list[LabelRecord],
    baseline: list[LabelRecord],
    config: GateConfig,
    consistency_candidate: float,
    consistency_baseline: float,
) -> BootstrapCI:
    """按 event_id 配对重采样；相同种子与输入恒得相同区间。"""
    baseline_by_id = {item.event_id: item for item in baseline}
    pairs = sorted(
        (
            (item, baseline_by_id[item.event_id])
            for item in candidate
            if item.event_id in baseline_by_id
        ),
        key=lambda pair: pair[0].event_id,
    )
    if not pairs:
        raise ValueError("no_paired_samples")

    rng = random.Random(config.metrics.bootstrap_seed)
    deltas: list[float] = []
    for _ in range(config.metrics.bootstrap_samples):
        drawn = [pairs[rng.randrange(len(pairs))] for _ in range(len(pairs))]
        candidate_score = compute_metrics(
            [item for item, _ in drawn], config, consistency=consistency_candidate
        ).score
        baseline_score = compute_metrics(
            [item for _, item in drawn], config, consistency=consistency_baseline
        ).score
        if candidate_score is None or baseline_score is None:
            raise ValueError("score_unavailable")
        deltas.append(candidate_score - baseline_score)

    alpha = config.metrics.ci_alpha
    return BootstrapCI(
        lower=_percentile(deltas, alpha / 2),
        upper=_percentile(deltas, 1 - alpha / 2),
        samples=len(deltas),
    )
