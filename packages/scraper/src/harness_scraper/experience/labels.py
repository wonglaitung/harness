"""P0.5 标签计算：decision_validity 与 forecast 结果分离，口径完全来自冻结配置。"""

from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from harness_scraper.experience.config import GateConfig
from harness_scraper.experience.models import Direction

_ABSTAIN = {Direction.OBSERVE.value, Direction.UNVERIFIED.value}
_DIRECTIONAL = {Direction.BULLISH.value, Direction.BEARISH.value}


class PriceCase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_id: str = Field(min_length=1)
    signal: str
    direction: Direction
    decision_valid: bool
    adjusted: bool
    as_of: date
    source_grade: str = "A"
    entry_price: float | None = None
    exit_price: float | None = None
    bench_entry: float | None = None
    bench_exit: float | None = None


class LabelResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_id: str
    decision_validity: bool
    sample_class: Literal["valid", "abstain", "invalid"]
    hit: bool
    adverse: bool
    excess: float
    benchmark: str | None
    reasons: list[str]


def _invalid_result(case: PriceCase, reasons: list[str], config: GateConfig) -> LabelResult:
    return LabelResult(
        event_id=case.event_id,
        decision_validity=case.decision_valid,
        sample_class="invalid",
        hit=False,
        adverse=True,
        excess=config.label_spec.thresholds.invalid_excess,
        benchmark=config.label_spec.benchmark_by_signal.get(case.signal),
        reasons=sorted(set(reasons)),
    )


def _abstain_result(case: PriceCase, config: GateConfig) -> LabelResult:
    return LabelResult(
        event_id=case.event_id,
        decision_validity=case.decision_valid,
        sample_class="abstain",
        hit=False,
        adverse=False,
        excess=0.0,
        benchmark=config.label_spec.benchmark_by_signal.get(case.signal),
        reasons=["abstain"],
    )


def compute_label(case: PriceCase, config: GateConfig) -> LabelResult:
    """计算单个样本的可复算标签；不读时钟、不调用外部服务。"""
    if case.direction.value in _ABSTAIN:
        return _abstain_result(case, config)

    reasons: list[str] = []
    if not case.decision_valid:
        reasons.append("decision_invalid")
    if not case.adjusted:
        reasons.append("adjustment_missing")
    if case.signal not in config.label_spec.benchmark_by_signal:
        reasons.append("benchmark_unmapped")

    if reasons:
        return _invalid_result(case, reasons, config)

    entry = case.entry_price
    exit_price = case.exit_price
    bench_entry = case.bench_entry
    bench_exit = case.bench_exit
    if entry is None or exit_price is None or bench_entry is None or bench_exit is None:
        return _invalid_result(case, ["price_missing_or_invalid"], config)
    if min(entry, exit_price, bench_entry, bench_exit) <= 0:
        return _invalid_result(case, ["price_invalid"], config)

    raw = (exit_price / entry - 1) - (bench_exit / bench_entry - 1)
    clip = config.label_spec.thresholds.excess_clip
    excess = max(-clip, min(clip, raw))
    thresholds = config.label_spec.thresholds
    bullish = case.direction.value == Direction.BULLISH.value
    hit = excess >= thresholds.hit if bullish else excess <= -thresholds.hit
    adverse = excess <= thresholds.adverse if bullish else excess >= -thresholds.adverse
    return LabelResult(
        event_id=case.event_id,
        decision_validity=case.decision_valid,
        sample_class="valid",
        hit=hit,
        adverse=adverse,
        excess=excess,
        benchmark=config.label_spec.benchmark_by_signal[case.signal],
        reasons=[],
    )


def compute_labels(cases: list[PriceCase], config: GateConfig) -> list[LabelResult]:
    """批量计算并按 event_id 排序，保证重跑输出一致。"""
    return [compute_label(case, config) for case in sorted(cases, key=lambda item: item.event_id)]
