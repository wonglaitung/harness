"""经验统计：从账本按信号汇总可观测的样本数、命中/逆行、置信区间与权重（不直接改规则）。"""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import asdict, dataclass
from pathlib import Path

from harness_scraper.experience.config import GateConfig
from harness_scraper.experience.ledger import LabelRecord

_HALF_LIFE_DAYS = 30.0
_Z_95 = 1.96


@dataclass(frozen=True)
class SignalExperience:
    signal: str
    source: str
    sample_window: list[str]
    sample_count: int
    valid_count: int
    invalid_count: int
    abstain_count: int
    A: float
    F: float
    R: float
    a_ci: list[float]
    f_ci: list[float]
    weight: float
    status: str


@dataclass(frozen=True)
class RuleExperience:
    rule_id: str
    signal: str
    source: str
    sample_window: list[str]
    sample_count: int
    valid_count: int
    invalid_count: int
    abstain_count: int
    A: float
    F: float
    R: float
    a_ci: list[float]
    f_ci: list[float]
    parent_a: float
    parent_f: float
    parent_r: float
    shrink_weight: float
    shrunk_a: float
    shrunk_f: float
    shrunk_r: float
    status: str = "observation"


@dataclass(frozen=True)
class ExperienceReport:
    signals: list[SignalExperience]
    rules: list[RuleExperience]
    input_digest: str


def _ratio(numerator: float, denominator: int) -> float:
    return numerator / denominator if denominator else 0.0


def _wilson(successes: int, count: int) -> list[float]:
    if count == 0:
        return [0.0, 0.0]
    p = successes / count
    denominator = 1 + _Z_95 * _Z_95 / count
    center = (p + _Z_95 * _Z_95 / (2 * count)) / denominator
    margin = (
        _Z_95
        * math.sqrt(p * (1 - p) / count + _Z_95 * _Z_95 / (4 * count * count))
        / denominator
    )
    return [max(0.0, center - margin), min(1.0, center + margin)]


def _digest(records: list[LabelRecord]) -> str:
    lines = [
        json.dumps(item.model_dump(mode="json"), sort_keys=True, ensure_ascii=False)
        for item in sorted(records, key=lambda record: record.event_id)
    ]
    return hashlib.sha256("\n".join(lines).encode("utf-8")).hexdigest()


def compute_experience(records: list[LabelRecord], config: GateConfig) -> ExperienceReport:
    """按信号来源汇总；低于最小有效样本数只标 observation，权重为 0。"""
    result: list[SignalExperience] = []
    for signal, source in sorted({(item.signal, item.source) for item in records}):
        subset = [
            item for item in records if item.signal == signal and item.source == source
        ]
        directional = [item for item in subset if item.sample_class in {"valid", "invalid"}]
        valid = [item for item in directional if item.sample_class == "valid"]
        invalid = [item for item in directional if item.sample_class == "invalid"]
        abstain = [item for item in subset if item.sample_class == "abstain"]
        verified = len(valid) >= config.metrics.min_valid_samples
        hits = sum(1 for item in directional if item.hit)
        adverses = sum(1 for item in directional if item.adverse)
        a = _ratio(hits, len(directional))
        f = _ratio(adverses, len(directional))
        r = _ratio(sum(item.excess for item in directional), len(directional))

        weight = 0.0
        if verified and directional:
            latest = max(item.as_of for item in directional)
            weights = [
                0.5 ** ((latest - item.as_of).days / _HALF_LIFE_DAYS)
                for item in directional
            ]
            total = sum(weights)
            weighted_hit = (
                sum(w for w, item in zip(weights, directional, strict=True) if item.hit)
                / total
            )
            weighted_adverse = (
                sum(w for w, item in zip(weights, directional, strict=True) if item.adverse)
                / total
            )
            weight = max(0.0, weighted_hit - weighted_adverse)
        result.append(
            SignalExperience(
                signal=signal,
                source=source,
                sample_window=[
                    min(item.as_of for item in subset).isoformat(),
                    max(item.as_of for item in subset).isoformat(),
                ]
                if subset
                else [],
                sample_count=len(directional),
                valid_count=len(valid),
                invalid_count=len(invalid),
                abstain_count=len(abstain),
                A=a,
                F=f,
                R=r,
                a_ci=_wilson(hits, len(directional)),
                f_ci=_wilson(adverses, len(directional)),
                weight=weight,
                status="verified" if verified else "observation",
            )
        )
    parents = {(item.signal, item.source): item for item in result}
    grouped: dict[tuple[str, str, str], list[LabelRecord]] = {}
    for item in records:
        if item.context is None:
            continue
        grouped.setdefault((item.context.rule_id, item.signal, item.source), []).append(item)
    rule_result: list[RuleExperience] = []
    for (rule_id, signal, source), subset in sorted(grouped.items()):
        directional = [item for item in subset if item.sample_class in {"valid", "invalid"}]
        valid = [item for item in directional if item.sample_class == "valid"]
        invalid = [item for item in directional if item.sample_class == "invalid"]
        abstain = [item for item in subset if item.sample_class == "abstain"]
        hits = sum(1 for item in directional if item.hit)
        adverses = sum(1 for item in directional if item.adverse)
        a = _ratio(hits, len(directional))
        f = _ratio(adverses, len(directional))
        r = _ratio(sum(item.excess for item in directional), len(directional))
        parent = parents.get((signal, source))
        parent_a = parent.A if parent else 0.0
        parent_f = parent.F if parent else 0.0
        parent_r = parent.R if parent else 0.0
        shrink = len(valid) / (len(valid) + config.metrics.min_valid_samples)
        rule_result.append(
            RuleExperience(
                rule_id=rule_id,
                signal=signal,
                source=source,
                sample_window=[
                    min(item.as_of for item in subset).isoformat(),
                    max(item.as_of for item in subset).isoformat(),
                ],
                sample_count=len(directional),
                valid_count=len(valid),
                invalid_count=len(invalid),
                abstain_count=len(abstain),
                A=a,
                F=f,
                R=r,
                a_ci=_wilson(hits, len(directional)),
                f_ci=_wilson(adverses, len(directional)),
                parent_a=parent_a,
                parent_f=parent_f,
                parent_r=parent_r,
                shrink_weight=shrink,
                shrunk_a=shrink * a + (1 - shrink) * parent_a,
                shrunk_f=shrink * f + (1 - shrink) * parent_f,
                shrunk_r=shrink * r + (1 - shrink) * parent_r,
            )
        )
    return ExperienceReport(signals=result, rules=rule_result, input_digest=_digest(records))


def write_experience_stats(path: Path, report: ExperienceReport) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "input_digest": report.input_digest,
        "signals": [asdict(item) for item in report.signals],
        "rules": [asdict(item) for item in report.rules],
    }
    path.write_text(json.dumps(payload, sort_keys=True, ensure_ascii=False), encoding="utf-8")


def load_experience_stats(path: Path) -> dict | None:
    if not path.exists():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    return data if isinstance(data, dict) else None
