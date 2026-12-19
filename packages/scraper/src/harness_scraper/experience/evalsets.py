"""P0.5 评测集切分：滚动前向窗口、结果边界清除、最终审计集隔离。"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta

from harness_scraper.experience.config import GateConfig


@dataclass(frozen=True)
class EvalSample:
    event_id: str
    as_of: date
    signal: str
    source_grade: str


@dataclass(frozen=True)
class WindowSplit:
    cutoff: date
    validation_start: date
    validation_end: date
    boundary_start: date
    train_ids: tuple[str, ...]
    validation_ids: tuple[str, ...]
    boundary_excluded_ids: tuple[str, ...]


@dataclass(frozen=True)
class EvalSplit:
    windows: tuple[WindowSplit, ...]
    audit_ids: tuple[str, ...]


def _order(sample: EvalSample) -> tuple[date, str]:
    return (sample.as_of, sample.event_id)


def split_eval_sets(samples: list[EvalSample], config: GateConfig) -> EvalSplit:
    """按冻结配置切分；最终审计集永不进入训练或验证。"""
    spec = config.eval_sets
    audit = sorted(
        (sample for sample in samples if sample.as_of >= spec.audit_start),
        key=_order,
    )
    pool = [sample for sample in samples if sample.as_of < spec.audit_start]
    audit_ids = tuple(sample.event_id for sample in audit)

    windows: list[WindowSplit] = []
    for cutoff in sorted(spec.cutoffs):
        validation_start = cutoff
        validation_end = cutoff + timedelta(days=spec.validation_days)
        boundary_start = validation_end - timedelta(days=spec.boundary_clear_days)
        train = sorted((item for item in pool if item.as_of < cutoff), key=_order)
        validation = sorted(
            (item for item in pool if validation_start <= item.as_of < boundary_start),
            key=_order,
        )
        boundary = sorted(
            (item for item in pool if boundary_start <= item.as_of <= validation_end),
            key=_order,
        )
        windows.append(
            WindowSplit(
                cutoff=cutoff,
                validation_start=validation_start,
                validation_end=validation_end,
                boundary_start=boundary_start,
                train_ids=tuple(item.event_id for item in train),
                validation_ids=tuple(item.event_id for item in validation),
                boundary_excluded_ids=tuple(item.event_id for item in boundary),
            )
        )
    return EvalSplit(windows=tuple(windows), audit_ids=audit_ids)
