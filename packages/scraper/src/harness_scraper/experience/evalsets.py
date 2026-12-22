"""P0.5 评测集切分：滚动前向窗口、结果边界清除、最终审计集隔离。"""

from __future__ import annotations

import hashlib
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


def is_audit_event(
    event_id: str, config: GateConfig, *, include_hash: bool = True
) -> bool:
    """永久审计归属：显式 ID 优先，实时事件按 event_id 哈希分桶。"""
    spec = config.eval_sets
    if event_id in spec.audit_event_ids:
        return True
    if not include_hash:
        return False
    digest = hashlib.sha256(f"{spec.audit_salt}|{event_id}".encode()).hexdigest()
    return int(digest[:8], 16) / 0xFFFFFFFF < spec.audit_ratio


def split_eval_sets(samples: list[EvalSample], config: GateConfig) -> EvalSplit:
    """永久审计集隔离；其余样本按最新日期生成滚动前向窗口。"""
    spec = config.eval_sets
    ordered = sorted(samples, key=_order)
    audit = [item for item in ordered if is_audit_event(item.event_id, config)]
    pool = [item for item in ordered if not is_audit_event(item.event_id, config)]
    audit_ids = tuple(item.event_id for item in audit)

    windows: list[WindowSplit] = []
    if pool:
        validation_end = max(item.as_of for item in pool)
        validation_start = validation_end - timedelta(days=spec.validation_days)
        boundary_start = validation_end - timedelta(days=spec.boundary_clear_days)
        train = [item for item in pool if item.as_of < validation_start]
        validation = [
            item
            for item in pool
            if validation_start <= item.as_of < boundary_start
        ]
        boundary = [
            item
            for item in pool
            if boundary_start <= item.as_of <= validation_end
        ]
        windows.append(
            WindowSplit(
                cutoff=validation_start,
                validation_start=validation_start,
                validation_end=validation_end,
                boundary_start=boundary_start,
                train_ids=tuple(item.event_id for item in train),
                validation_ids=tuple(item.event_id for item in validation),
                boundary_excluded_ids=tuple(item.event_id for item in boundary),
            )
        )
    return EvalSplit(windows=tuple(windows), audit_ids=audit_ids)
