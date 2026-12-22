"""run_goal 报告摄取：LLM 抽事件、代码 gate 校验、回原文定位、严格价格标签。"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from harness_scraper.experience.agents import _client
from harness_scraper.experience.assets import directional_grades, load_assets
from harness_scraper.experience.bundle import asset_version_for
from harness_scraper.experience.capture import capture_gaps
from harness_scraper.experience.config import load_gate_config
from harness_scraper.experience.extract import SYSTEM_PROMPT, _build_event, call_json_array
from harness_scraper.experience.gate import collect_event_ids, validate_event
from harness_scraper.experience.injection import build_asset_prompt
from harness_scraper.experience.labels import PriceCase, compute_label
from harness_scraper.experience.ledger import LabelRecord, serialize_ledger
from harness_scraper.experience.prices import _ticker, fetch_prices

_ALPHA_REPORT = re.compile(r"alpha\d", re.IGNORECASE)
_SNAPSHOT_PROMPT_LIMIT = 5
_SNAPSHOT_CHARS = 3000


@dataclass(frozen=True)
class ReportIngestResult:
    reports: int
    candidates: int
    accepted: int
    rejected: int
    labeled: int
    written: list[str]
    errors: list[str]


def _snapshot_index(snapshot_dir: Path) -> list[tuple[str, str, str]]:
    result: list[tuple[str, str, str]] = []
    for meta_path in sorted(snapshot_dir.glob("*/snapshot.meta.json")):
        snapshot_path = meta_path.parent / "snapshot.txt"
        if not snapshot_path.exists():
            continue
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            text = snapshot_path.read_text(encoding="utf-8")
            result.append((meta_path.parent.name, text, str(meta.get("url", ""))))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            continue
    return result


def _match_snapshot(
    payload: dict[str, Any], snapshots: list[tuple[str, str, str]]
) -> tuple[str, str, str] | None:
    quotes = [
        str(item.get("quote", "")) for item in payload.get("evidence", []) if item.get("quote")
    ]
    if not quotes:
        return None
    scored = [
        (sum(quote in entry[1] for quote in quotes), entry) for entry in snapshots
    ]
    best_score, best = max(scored, key=lambda item: item[0], default=(0, None))
    if best_score == 0:
        return None
    complete = [entry for _, entry in scored if all(quote in entry[1] for quote in quotes)]
    return complete[0] if complete else best


def _report_day(path: Path) -> date | None:
    match = re.search(r"\d{4}-\d{2}-\d{2}", str(path.parent))
    return date.fromisoformat(match.group(0)) if match else None


def _snapshot_context(snapshots: list[tuple[str, str, str]]) -> str:
    lines = [
        "可用的原文快照（evidence.quote 必须逐字复制自下面的快照片段；"
        "报告正文/汇总/表格中的转述不能作为 quote；"
        "快照中没有逐字原文的事实请放入 findings/unmapped 或不输出事件）：",
    ]
    for snapshot_id, text, url in snapshots[:_SNAPSHOT_PROMPT_LIMIT]:
        lines.append(f"- {snapshot_id} ({url}): {text[:_SNAPSHOT_CHARS]}")
    return "\n".join(lines)


async def ingest_reports(
    reports_dir: Path,
    snapshots_dir: Path,
    config_path: Path,
    ontology_path: Path,
    rules_path: Path,
    events_dir: Path,
    ledger_path: Path,
    gaps_path: Path | None,
    model_identifier: str,
    today: date,
    max_events_per_report: int = 3,
    max_reports: int = 5,
) -> ReportIngestResult:
    """只处理 alphaN 单事件报告，证据必须回工具快照逐字定位。"""
    config = load_gate_config(config_path)
    assets = load_assets(ontology_path, rules_path)
    allowed = set(assets.ontology.signals) | set(assets.ontology.alias_index)
    grade_set = directional_grades(assets.ontology)
    effective_date_signals = assets.ontology.effective_date_signals
    asset_prompt, _ = build_asset_prompt(ontology_path, rules_path)
    snapshots = _snapshot_index(snapshots_dir)
    snapshot_context = _snapshot_context(snapshots)
    reports = [
        path
        for path in sorted(reports_dir.glob("*/stocks/*.md"))
        if _ALPHA_REPORT.search(path.stem)
    ][-max_reports:]
    client = _client(model_identifier)
    candidates = 0
    accepted = 0
    rejected = 0
    errors: list[str] = []
    new_records: list[LabelRecord] = []
    written: list[str] = []
    cutoff = today - timedelta(days=config.eval_sets.boundary_clear_days)
    known_event_ids = set(collect_event_ids(events_dir))
    asset_version = asset_version_for(ontology_path)

    for report_path in reports:
        day = _report_day(report_path)
        if day is None:
            continue
        run_id = f"report-{day.strftime('%Y%m%d')}"
        prompt = report_path.read_text(encoding="utf-8") + "\n\n" + snapshot_context
        try:
            items = (await call_json_array(
                client,
                prompt,
                f"{SYSTEM_PROMPT}\n{asset_prompt}\n"
                "报告摄取额外约束：evidence 只能引用用户消息中“可用的原文快照”片段，"
                "不得引用报告正文；quote 必须在所选快照中逐字存在。",
            ))[:max_events_per_report]
        except (ValueError, json.JSONDecodeError):
            errors.append("llm_response_invalid")
            continue
        except Exception:
            errors.append("llm_call_failed")
            continue
        candidates += len(items)
        for item in items:
            matched = _match_snapshot(item, snapshots)
            if matched is None:
                rejected += 1
                errors.append("evidence_not_in_snapshot")
                continue
            snapshot_id, snapshot_text, source_url = matched
            try:
                event = _build_event(
                    item, snapshot_id, snapshot_text, day, source_url,
                    model_identifier, run_id, allowed, grade_set,
                    effective_date_signals,
                    asset_version=asset_version,
                    rule_slices=assets.rules.slices,
                    alias_index=assets.ontology.alias_index,
                )
            except (ValidationError, ValueError, TypeError) as exc:
                rejected += 1
                detail = (
                    str(exc).splitlines()[0][:80]
                    if isinstance(exc, ValueError)
                    else type(exc).__name__
                )
                errors.append(f"event_schema_invalid:{detail}")
                continue
            target = events_dir / day.strftime("%Y-%m-%d") / "reports"
            target.mkdir(parents=True, exist_ok=True)
            event_path = target / f"{event.event_id.replace('|', '_')}.json"
            if event_path.exists():
                continue
            temp_path = target / f".{event_path.name}.tmp"
            temp_path.write_text(event.model_dump_json(), encoding="utf-8")
            report = validate_event(
                temp_path, snapshots_dir, ontology_path, rules_path, known_event_ids
            )
            if not report.ok:
                rejected += 1
                errors.extend(report.errors)
                if gaps_path is not None:
                    capture_gaps(temp_path, report, gaps_path)
                temp_path.unlink(missing_ok=True)
                continue
            temp_path.replace(event_path)
            known_event_ids.add(event.event_id)
            accepted += 1
            written.append(str(event_path))

            code = event.subject.code
            benchmark = config.label_spec.benchmark_by_signal.get(event.signal)
            if (
                event.facts.source_grade == "A"
                and code.isdigit()
                and len(code) == 5
                and benchmark
                and date.fromisoformat(event.facts.event_date) <= cutoff
            ):
                end = date.fromisoformat(event.facts.event_date) + timedelta(
                    days=config.eval_sets.boundary_clear_days * 3
                )
                try:
                    prices = fetch_prices(
                        _ticker(code), benchmark, date.fromisoformat(event.facts.event_date), end
                    )
                except Exception:
                    errors.append("price_fetch_failed")
                    prices = None
                if prices:
                    entry, exit_price, bench_entry, bench_exit = prices
                    case = PriceCase(
                        event_id=event.event_id,
                        signal=event.signal,
                        direction=event.judgment.direction,
                        decision_valid=True,
                        adjusted=True,
                        as_of=date.fromisoformat(event.facts.event_date),
                        source_grade=event.facts.source_grade,
                        entry_price=entry,
                        exit_price=exit_price,
                        bench_entry=bench_entry,
                        bench_exit=bench_exit,
                    )
                    result = compute_label(case, config)
                    new_records.append(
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
                            source="run_goal_report",
                        )
                    )

    ledger_path.parent.mkdir(parents=True, exist_ok=True)
    existing = [LabelRecord.model_validate(item) for item in _read_jsonl(ledger_path)]
    merged = {item.event_id: item for item in existing}
    merged.update({item.event_id: item for item in new_records})
    ledger_path.write_text(
        serialize_ledger(list(merged.values())) + "\n" if merged else "", encoding="utf-8"
    )
    return ReportIngestResult(
        reports=len(reports),
        candidates=candidates,
        accepted=accepted,
        rejected=rejected,
        labeled=len(new_records),
        written=sorted(written),
        errors=sorted(set(errors)),
    )


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
