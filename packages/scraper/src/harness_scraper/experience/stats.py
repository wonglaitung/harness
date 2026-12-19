"""经验统计：从账本按信号汇总可观测的样本数、命中/逆行与权重（不直接改规则）。"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

from harness_scraper.experience.config import GateConfig
from harness_scraper.experience.ledger import LabelRecord


@dataclass(frozen=True)
class SignalExperience:
    signal: str
    source: str
    sample_window: list[str]
    sample_count: int
    valid_count: int
    A: float
    F: float
    R: float
    weight: float
    status: str


@dataclass(frozen=True)
class ExperienceReport:
    signals: list[SignalExperience]


def _ratio(numerator: float, denominator: int) -> float:
    return numerator / denominator if denominator else 0.0


def compute_experience(records: list[LabelRecord], config: GateConfig) -> ExperienceReport:
    """按信号汇总；低于最小有效样本数只标 observation，权重为 0。"""
    result: list[SignalExperience] = []
    for signal, source in sorted({(item.signal, item.source) for item in records}):
        subset = [
            item for item in records if item.signal == signal and item.source == source
        ]
        directional = [item for item in subset if item.sample_class in {"valid", "invalid"}]
        valid = [item for item in directional if item.sample_class == "valid"]
        verified = len(valid) >= config.metrics.min_valid_samples
        a = _ratio(sum(1 for item in directional if item.hit), len(directional))
        f = _ratio(sum(1 for item in directional if item.adverse), len(directional))
        r = _ratio(sum(item.excess for item in directional), len(directional))
        result.append(
            SignalExperience(
                signal=signal,
                source=source,
                sample_window=[
                    min(item.as_of for item in subset).isoformat(),
                    max(item.as_of for item in subset).isoformat(),
                ] if subset else [],
                sample_count=len(directional),
                valid_count=len(valid),
                A=a,
                F=f,
                R=r,
                weight=max(0.0, a - f) if verified else 0.0,
                status="verified" if verified else "observation",
            )
        )
    return ExperienceReport(signals=result)


def write_experience_stats(path: Path, report: ExperienceReport) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"signals": [asdict(item) for item in report.signals]}
    path.write_text(json.dumps(payload, sort_keys=True, ensure_ascii=False), encoding="utf-8")


def load_experience_stats(path: Path) -> dict | None:
    if not path.exists():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    return data if isinstance(data, dict) else None
