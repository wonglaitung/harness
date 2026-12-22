"""价格标签：按冻结口径拉取 T+1 开盘 / T+10 复权收盘并回填账本。"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date, timedelta
from importlib import import_module
from pathlib import Path

from pydantic import ValidationError

from harness_scraper.experience.config import load_gate_config
from harness_scraper.experience.labels import PriceCase, compute_label
from harness_scraper.experience.ledger import (
    DecisionContext,
    LabelRecord,
    load_ledger,
    to_record,
    upsert_labels,
)
from harness_scraper.experience.models import EventDocument


@dataclass(frozen=True)
class LabelReport:
    scanned: int
    labeled: int
    skipped: int
    failed: int
    written: list[str]
    errors: list[str]


def _ticker(code: str) -> str:
    normalized = code.upper().removesuffix(".HK")
    return f"{int(normalized):04d}.HK" if normalized.isdigit() else code


def fetch_prices(
    ticker: str,
    benchmark: str,
    start: date,
    end: date,
) -> tuple[float, float, float, float] | None:
    """返回 (entry, exit, bench_entry, bench_exit)；数据不足返回 None。"""
    yf = import_module("yfinance")

    stock = yf.Ticker(ticker).history(
        start=start.isoformat(), end=end.isoformat(), auto_adjust=True
    )
    bench = yf.Ticker(benchmark).history(
        start=start.isoformat(), end=end.isoformat(), auto_adjust=True
    )
    bench_rows = {stamp.date(): row for stamp, row in bench.iterrows()}
    common = [
        stamp.date()
        for stamp, _ in stock.iterrows()
        if stamp.date() > start and stamp.date() in bench_rows
    ][:10]
    if len(common) < 10:
        return None
    stock_rows = {stamp.date(): row for stamp, row in stock.iterrows()}
    entry = float(stock_rows[common[0]]["Open"])
    exit_price = float(stock_rows[common[-1]]["Close"])
    bench_entry = float(bench_rows[common[0]]["Open"])
    bench_exit = float(bench_rows[common[-1]]["Close"])
    if min(entry, exit_price, bench_entry, bench_exit) <= 0:
        return None
    return entry, exit_price, bench_entry, bench_exit


def _trading_days_elapsed(start: date, end: date) -> int:
    if end <= start:
        return 0
    yf = import_module("yfinance")
    history = yf.Ticker("^HSI").history(
        start=start.isoformat(),
        end=(end + timedelta(days=1)).isoformat(),
        auto_adjust=False,
    )
    return sum(1 for stamp in history.index if start < stamp.date() <= end)


def label_pending(
    events_dir: Path,
    ledger_path: Path,
    config_path: Path,
    today: date,
    report_events_dir: Path | None = None,
) -> LabelReport:
    """为结果窗口已满、尚未打标签的事件回填标签；重复执行幂等。"""
    config = load_gate_config(config_path)
    known_ids = {item.event_id for item in load_ledger(ledger_path)}
    records: list[LabelRecord] = []
    written: list[str] = []
    errors: list[str] = []
    skipped = 0
    failed = 0
    scanned = 0

    paths = list(events_dir.glob("*/stocks/*.json"))
    if report_events_dir:
        paths += list(report_events_dir.glob("*/reports/*.json"))
    for event_path in sorted(paths):
        scanned += 1
        try:
            event = EventDocument.model_validate(
                json.loads(event_path.read_text(encoding="utf-8"))
            )
        except (OSError, UnicodeDecodeError, ValueError, ValidationError):
            failed += 1
            errors.append("event_unreadable")
            continue
        if event.event_id in known_ids:
            skipped += 1
            continue
        event_date = event.facts.event_date
        try:
            day = date.fromisoformat(event_date)
        except ValueError:
            failed += 1
            errors.append("event_date_invalid")
            continue
        try:
            elapsed = _trading_days_elapsed(day, today)
        except Exception:
            failed += 1
            errors.append("trading_calendar_failed")
            continue
        if elapsed < config.label_spec.horizon_trading_days:
            skipped += 1
            continue
        benchmark = config.label_spec.benchmark_by_signal.get(event.signal)
        if benchmark is None:
            failed += 1
            errors.append("benchmark_unmapped")
            continue
        try:
            end = day + timedelta(days=config.label_spec.horizon_trading_days * 3)
            prices = fetch_prices(_ticker(event.subject.code), benchmark, day, end)
        except Exception:
            failed += 1
            errors.append("price_fetch_failed")
            continue
        if prices is None:
            failed += 1
            errors.append("insufficient_prices")
            continue
        entry, exit_price, bench_entry, bench_exit = prices
        case = PriceCase(
            event_id=event.event_id,
            signal=event.signal,
            direction=event.judgment.direction,
            decision_valid=True,
            adjusted=True,
            as_of=day,
            source_grade=event.facts.source_grade,
            entry_price=entry,
            exit_price=exit_price,
            bench_entry=bench_entry,
            bench_exit=bench_exit,
        )
        source = "run_goal_report" if "report_events" in event_path.parts else "gate"
        context = DecisionContext(
            rule_id=event.provenance.rule_id,
            asset_version=event.provenance.asset_version,
            source_grade=event.facts.source_grade,
            macro_direction=event.judgment.macro_direction,
            position_cap=event.judgment.position_cap,
            direction=event.judgment.direction,
            abstain=event.judgment.direction in {"观望", "待验证"},
            effective_date_required=event.provenance.effective_date_required,
            effective_date_present=event.facts.effective_date is not None,
        )
        record = to_record(case, compute_label(case, config)).model_copy(
            update={"source": source, "context": context}
        )
        records.append(record)
        written.append(event.event_id)

    if records:
        upsert_labels(ledger_path, records)
    return LabelReport(
        scanned=scanned,
        labeled=len(records),
        skipped=skipped,
        failed=failed,
        written=sorted(written),
        errors=sorted(set(errors)),
    )
