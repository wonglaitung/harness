"""历史报告导入：先验挖掘 + 严格口径价格重算（legacy 与 gate 账本隔离）。"""

from __future__ import annotations

import json
import re
from collections import Counter
from dataclasses import asdict, dataclass
from datetime import date, timedelta
from pathlib import Path
from typing import cast

import yaml

from harness_scraper.experience.config import load_gate_config
from harness_scraper.experience.labels import PriceCase, compute_label
from harness_scraper.experience.ledger import LabelRecord, serialize_ledger
from harness_scraper.experience.models import Direction
from harness_scraper.experience.prices import _ticker, fetch_prices

_CODE_PATTERN = re.compile(r"(?<!\d)(\d{5})\.HK", re.IGNORECASE)
_CODE_FIELD = re.compile(r"(?:代码|证券代码)[:：]\s*(\d{5})")
_DATE_PATTERN = re.compile(r"\d{4}-\d{2}-\d{2}")
_GRADE_PATTERN = re.compile(r"来源等级\*\*：\s*\*{0,2}\s*([ABC])")


@dataclass(frozen=True)
class LegacyReport:
    path: Path
    day: date
    signal: str
    source_grade: str
    executable: bool
    direction: str
    codes: tuple[str, ...]
    macro_direction: str
    position_cap: float | None
    scores: dict[str, int]


@dataclass(frozen=True)
class LegacyPriors:
    reports: int
    by_signal: dict[str, int]
    by_grade: dict[str, int]
    executable: int
    macro: dict[str, int]
    aliases: dict[str, list[str]]
    alias_counts: dict[str, int]
    false_positives: list[str]


@dataclass(frozen=True)
class ImportReport:
    reports: int
    strict_candidates: int
    imported: int
    skipped: int
    merged_signals: int
    merged_aliases: int
    errors: list[str]


def _signal_from_text(text: str, aliases: dict[str, str]) -> str:
    for alias, signal in sorted(aliases.items(), key=lambda item: -len(item[0])):
        if alias in text:
            return signal
    return ""


def parse_report(path: Path, aliases: dict[str, str]) -> LegacyReport | None:
    match = _DATE_PATTERN.search(str(path.parent))
    if match is None:
        return None
    text = path.read_text(encoding="utf-8", errors="ignore")
    head = "\n".join(text.splitlines()[:60])
    signal = _signal_from_text(head, aliases)
    if not signal:
        return None
    grade_match = _GRADE_PATTERN.search(head)
    grade = grade_match.group(1) if grade_match else "C"
    exec_match = re.search(r"可执行性\*\*：\*\*([^\n]+)", head)
    exec_value = exec_match.group(1) if exec_match else ""
    executable = "可执行" in exec_value and "待验证" not in exec_value
    direction = next(
        (value for value in ("看多", "看空", "观望", "待验证") if value in head),
        "待验证",
    )
    codes = tuple(sorted(set(_CODE_PATTERN.findall(head)) | set(_CODE_FIELD.findall(head))))
    macro = next(
        (value for value in ("加息周期未结束", "降息周期开启", "暂停/观望") if value in head),
        "",
    )
    cap_match = re.search(r"仓位上限\*\*：\*\*\s*(\d+(?:\.\d+)?)%", head)
    scores: dict[str, int] = {}
    for key in ("确定性", "时效性", "赚钱概率"):
        row = re.search(rf"\| {key} \| ([^|]+) \|", head)
        if row:
            scores[key] = sum(1 for char in row.group(1) if char in "★☆")
    return LegacyReport(
        path=path,
        day=date.fromisoformat(match.group(0)),
        signal=signal,
        source_grade=grade,
        executable=executable,
        direction=direction,
        codes=codes,
        macro_direction=macro,
        position_cap=float(cap_match.group(1)) / 100 if cap_match else None,
        scores=scores,
    )


def _alias_candidates(stem: str) -> set[str]:
    candidates = set()
    for part in re.split(r"[-—_]+", stem):
        cleaned = part.strip()
        if 2 <= len(cleaned) <= 12 and not cleaned.isdigit():
            candidates.add(cleaned)
    return candidates


def mine_priors(reports: list[LegacyReport]) -> LegacyPriors:
    signal_counts: dict[str, int] = {}
    grade_counts: dict[str, int] = {}
    macro_counts: dict[str, int] = {}
    alias_counts: Counter[tuple[str, str]] = Counter()
    false_positives: set[str] = set()
    executable = 0
    for item in reports:
        signal_counts[item.signal] = signal_counts.get(item.signal, 0) + 1
        grade_counts[item.source_grade] = grade_counts.get(item.source_grade, 0) + 1
        if item.macro_direction:
            macro_counts[item.macro_direction] = macro_counts.get(item.macro_direction, 0) + 1
        if item.executable:
            executable += 1
        for alias in _alias_candidates(item.path.stem):
            alias_counts[(item.signal, alias)] += 1
        for line in item.path.read_text(encoding="utf-8", errors="ignore").splitlines()[:30]:
            if "可执行性" in line and "缺" in line:
                false_positives.add(line.strip()[:120])
                break
    aliases: dict[str, list[str]] = {}
    for signal in sorted(signal_counts):
        aliases[signal] = sorted(
            alias for candidate, alias in alias_counts if candidate == signal
        )
    return LegacyPriors(
        reports=len(reports),
        by_signal=dict(sorted(signal_counts.items())),
        by_grade=dict(sorted(grade_counts.items())),
        executable=executable,
        macro=dict(sorted(macro_counts.items())),
        aliases=aliases,
        alias_counts={
            f"{signal}|{alias}": count for (signal, alias), count in sorted(alias_counts.items())
        },
        false_positives=sorted(false_positives),
    )


def write_priors(path: Path, priors: LegacyPriors) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(asdict(priors), sort_keys=True, ensure_ascii=False)
    path.write_text(payload, encoding="utf-8")


def auto_merge_priors(
    priors: LegacyPriors,
    ontology_path: Path,
    rules_path: Path,
    min_reports: int = 5,
) -> tuple[int, int]:
    """只把达到阈值的信号/标题别名合并进本体；别名冲突跳过。"""
    ontology = yaml.safe_load(ontology_path.read_text(encoding="utf-8"))
    signals = ontology.get("signals")
    if not isinstance(signals, dict):
        raise ValueError("ontology_missing_signals")
    owners: dict[str, str] = {}
    for name, spec in signals.items():
        for alias in spec.get("aliases", []):
            if alias in owners:
                raise ValueError(f"alias_conflict: {alias}")
            owners[alias] = name
    merged_signals = 0
    merged_aliases = 0
    for signal, count in priors.by_signal.items():
        if count < min_reports:
            continue
        if signal not in signals:
            signals[signal] = {"aliases": []}
            nodes = ontology.get("nodes", {})
            conditions = nodes.get("conditions", {})
            transmissions = nodes.setdefault("transmissions", {})
            transmission = f"{signal}_transmission"
            transmissions[transmission] = {
                "chain": ["待复核", "价格传导"],
                "logic": "历史报告先验合并信号，传导链待人工复核。",
            }
            relations = ontology.setdefault("relations", [])
            relations.append(
                {
                    "type": "transmits_via",
                    "from": f"signal.{signal}",
                    "to": f"transmission.{transmission}",
                }
            )
            for name, spec in sorted(conditions.items()):
                if spec.get("kind") != "required_effective_date":
                    relations.append(
                        {"type": "requires", "from": f"signal.{signal}", "to": f"condition.{name}"}
                    )
            for name in sorted(nodes.get("invalidators", {})):
                relations.append(
                    {
                        "type": "invalidated_by",
                        "from": f"signal.{signal}",
                        "to": f"invalidator.{name}",
                    }
                )
            for name in sorted(nodes.get("outcomes", {})):
                relations.append(
                    {
                        "type": "observed_in",
                        "from": f"signal.{signal}",
                        "to": f"outcome.{name}",
                    }
                )
            merged_signals += 1
        aliases = signals[signal].setdefault("aliases", [])
        for alias in priors.aliases.get(signal, []):
            if priors.alias_counts.get(f"{signal}|{alias}", 0) < min_reports:
                continue
            if alias in owners:
                continue
            owners[alias] = signal
            aliases.append(alias)
            merged_aliases += 1
    ontology_path.write_text(
        yaml.safe_dump(ontology, sort_keys=False, allow_unicode=True), encoding="utf-8"
    )
    return merged_signals, merged_aliases


def import_legacy(
    reports_dir: Path,
    config_path: Path,
    ontology_path: Path,
    rules_path: Path,
    ledger_path: Path,
    priors_path: Path,
    today: date,
    merge: bool = True,
) -> ImportReport:
    """先验自动入库；严格样本用真实价格重算标签后写入隔离账本。"""
    config = load_gate_config(config_path)
    ontology = yaml.safe_load(ontology_path.read_text(encoding="utf-8"))
    aliases: dict[str, str] = {}
    for signal, spec in ontology["signals"].items():
        for alias in spec.get("aliases", []):
            aliases[alias] = signal

    parsed = [
        item
        for path in sorted(reports_dir.glob("*/stocks/*.md"))
        if (item := parse_report(path, aliases)) is not None
    ]
    priors = mine_priors(parsed)
    write_priors(priors_path, priors)
    if merge:
        merged_signals, merged_aliases = auto_merge_priors(priors, ontology_path, rules_path)
    else:
        merged_signals, merged_aliases = 0, 0

    cutoff = today - timedelta(days=config.eval_sets.boundary_clear_days)
    strict = [
        item
        for item in parsed
        if item.source_grade == "A" and len(item.codes) == 1 and item.day <= cutoff
    ]
    records: list[LabelRecord] = []
    errors: list[str] = []
    for item in strict:
        benchmark = config.label_spec.benchmark_by_signal.get(item.signal)
        if benchmark is None:
            errors.append("benchmark_unmapped")
            continue
        end = item.day + timedelta(days=config.eval_sets.boundary_clear_days * 3)
        try:
            prices = fetch_prices(_ticker(item.codes[0]), benchmark, item.day, end)
        except Exception:
            errors.append("price_fetch_failed")
            continue
        if prices is None:
            errors.append("insufficient_prices")
            continue
        entry, exit_price, bench_entry, bench_exit = prices
        case = PriceCase(
            event_id=f"legacy|{item.signal}|{item.codes[0]}|{item.day.isoformat()}",
            signal=item.signal,
            direction=cast(Direction, item.direction),
            decision_valid=True,
            adjusted=True,
            as_of=item.day,
            source_grade=item.source_grade,
            entry_price=entry,
            exit_price=exit_price,
            bench_entry=bench_entry,
            bench_exit=bench_exit,
        )
        result = compute_label(case, config)
        records.append(
            LabelRecord(
                event_id=case.event_id,
                signal=case.signal,
                source_grade=case.source_grade,
                as_of=case.as_of,
                decision_validity=result.decision_validity,
                sample_class=result.sample_class,
                hit=result.hit,
                adverse=result.adverse,
                excess=result.excess,
                source="legacy_report",
            )
        )

    ledger_path.parent.mkdir(parents=True, exist_ok=True)
    ledger_path.write_text(serialize_ledger(records) + "\n" if records else "", encoding="utf-8")
    return ImportReport(
        reports=len(parsed),
        strict_candidates=len(strict),
        imported=len(records),
        skipped=len(parsed) - len(records),
        merged_signals=merged_signals,
        merged_aliases=merged_aliases,
        errors=sorted(set(errors)),
    )
