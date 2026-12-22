"""每日事件抽取：原文快照 → LLM 提案 → 确定性 gate → 结构化事件 JSON。"""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from harness_scraper.experience.agents import _client, call_llm
from harness_scraper.experience.assets import directional_grades, load_assets, match_rule_id
from harness_scraper.experience.bundle import asset_version_for
from harness_scraper.experience.capture import capture_gaps
from harness_scraper.experience.gate import (
    _parse_amount,
    _parse_date,
    _parse_month_day,
    collect_event_ids,
    conflict_requires_abstain,
    validate_event,
)
from harness_scraper.experience.models import EventDocument

SYSTEM_PROMPT = (
    "你是港股事件抽取助手。只输出 JSON 数组，不要 Markdown 或解释。"
    "字段名不加前缀：subject 用 {type,code}，"
    "facts 用 {event_date,effective_date,amount,unit,source_grade,source_url,as_of}，"
    "evidence 用 {field,quote,parsed_value,parser}，field 只能是 event_date/effective_date/amount；"
    "amount 的 quote 只放一个可解析金额（如 8.5亿港元 / 850M / 850,000,000港元），"
    "单位换算后写 facts.amount（整数港元）；不要把目标价区间或多个数字塞进同一 quote；"
    "effective_date 为空时不要生成 effective_date 证据。"
    "示例：[{\"signal\":\"buyback_wave\",\"suggested_signal\":\"buyback_wave\","
    "\"subject\":{\"type\":\"stock\",\"code\":\"00700\"},"
    "\"facts\":{\"event_date\":\"2026-04-05\",\"effective_date\":null,\"amount\":150000000,"
    "\"unit\":\"HKD\",\"source_grade\":\"A\",\"source_url\":\"\",\"as_of\":\"\"},"
    "\"judgment\":{\"direction\":\"看多\",\"macro_direction\":\"pause\",\"position_cap\":0.0,"
    "\"horizon\":10,\"abstain_reason\":null,\"rationale\":\"至少二十字的判断理由\"},"
    "\"evidence\":[{\"field\":\"amount\",\"quote\":\"1.5亿港元\",\"parsed_value\":150000000,"
    "\"parser\":\"amount_regex_v1\"}],\"unmapped\":[],\"findings\":[],\"conflicts\":[]}]。"
    "signal 只能是 hk_stock_connect_inflow/buyback_wave/game_license/index_inclusion/"
    "sector_resonance/analyst_upgrade/bear_bull_cert/policy_regulatory_easing/"
    "ipo_supply_expansion/earnings_release/share_reduction_placement；"
    "subject.type 只能是 stock/index/sector/policy/institution；"
    "subject.code 规则：stock 必须是原文可核验的港股代码（可写 02513 或 2513.HK，"
    "由代码规范化为 5 位数字），缺股票代码的事件不要输出；"
    "index/sector/policy/institution 填原文中的指数代码或固定简称"
    "（如 HSTECH/半导体/平台经济），不得为空或臆造；"
    "source_grade 只能是 A/B/C；direction 只能是 看多/看空/观望/待验证；"
    "macro_direction 只能是 hike_unended/pause/cut_cycle；"
    "parser 只能是 amount_regex_v1/date_iso_v1。"
    "quote 必须从原文逐字复制。原文含可核验数字和时间就输出事件；"
    "缺少证券代码时 code 可留空，不要因此拒绝。"
    "conflicts 每条必须含 {field,values,source_grades}，values/source_grades 长度一致且至少 2 项；"
    "同级最高来源冲突由代码降级为待验证，links 只能引用已存在的 event_id。"
    "没有充分证据时不要输出事件，宁缺毋滥。"
)


def schema_error_detail(exc: Exception) -> str:
    """把校验异常压成单行可观测错误码：loc:type 或单行消息。"""
    if isinstance(exc, ValidationError):
        errors = exc.errors()
        if errors:
            first = errors[0]
            loc = ".".join(str(part) for part in first.get("loc", ()))
            return f"{loc}:{first.get('type', 'invalid')}"[:80]
        return "ValidationError"
    if isinstance(exc, ValueError):
        message = str(exc).splitlines()[0][:80]
        return message or "ValueError"
    return type(exc).__name__


@dataclass(frozen=True)
class ExtractionReport:
    snapshot_id: str
    candidates: int
    accepted: int
    rejected: int
    written: list[str]
    errors: list[str]


async def call_json_array(
    client: Any,
    prompt: str,
    system: str,
    attempts: int = 2,
) -> list[dict[str, Any]]:
    """调用模型并要求 JSON 数组；解析失败时带错误反馈再试一次。"""
    current_prompt = prompt
    last_error: Exception | None = None
    for _attempt in range(attempts):
        response = await call_llm(
            client,
            messages=[{"role": "user", "content": current_prompt}],
            system=system,
        )
        try:
            return _parse_payload(response.content)
        except (ValueError, json.JSONDecodeError) as exc:
            last_error = exc
            current_prompt = (
                prompt
                + f"\n\n上次输出无法解析为 JSON 数组（{type(exc).__name__}: {exc}）。"
                + "请严格只输出 JSON 数组，不要 Markdown 或解释。"
            )
    if last_error is not None:
        raise last_error
    raise ValueError("llm_response_invalid")


def _parse_payload(content: str) -> list[dict[str, Any]]:
    try:
        data = json.loads(content)
    except json.JSONDecodeError:
        start = min((pos for pos in (content.find("["), content.find("{")) if pos >= 0), default=-1)
        end = max(content.rfind("]"), content.rfind("}"))
        if start < 0 or end <= start:
            raise ValueError("llm_response_not_json") from None
        data = json.loads(content[start : end + 1])
    if isinstance(data, dict):
        return [data]
    if not isinstance(data, list):
        raise ValueError("llm_response_not_array")
    return [item for item in data if isinstance(item, dict)]


_SIGNAL_KEYWORDS = (
    ("港股通", "hk_stock_connect_inflow"),
    ("南向", "hk_stock_connect_inflow"),
    ("回购", "buyback_wave"),
    ("版号", "game_license"),
    ("指数纳入", "index_inclusion"),
    ("指数调整", "index_inclusion"),
    ("投行", "analyst_upgrade"),
    ("牛熊证", "bear_bull_cert"),
    ("融资新规", "policy_regulatory_easing"),
    ("行动方案", "policy_regulatory_easing"),
    ("政策松绑", "policy_regulatory_easing"),
    ("监管", "policy_regulatory_easing"),
    ("IPO", "ipo_supply_expansion"),
    ("ipo", "ipo_supply_expansion"),
    ("递表", "ipo_supply_expansion"),
    ("打新", "ipo_supply_expansion"),
    ("制度红利", "ipo_supply_expansion"),
    ("募资", "ipo_supply_expansion"),
    ("业绩预告", "earnings_release"),
    ("业绩", "earnings_release"),
    ("财报", "earnings_release"),
    ("营收", "earnings_release"),
    ("利润", "earnings_release"),
    ("减持", "share_reduction_placement"),
    ("配售", "share_reduction_placement"),
)
_GRADE_ALIASES = {
    "a": "A", "official": "A", "官方": "A",
    "b": "B", "media": "B", "财经媒体": "B",
    "c": "C", "secondary": "C",
}
_DIRECTIONS = {"看多", "看空", "观望", "待验证"}
_MACRO = {"hike_unended", "pause", "cut_cycle"}
_SUBJECT_TYPES = {"stock", "index", "sector", "policy", "institution"}
_EVIDENCE_FIELDS = {"event_date", "effective_date", "amount"}


def _normalize_signal(raw_text: str, payload: dict[str, Any], allowed: set[str]) -> str:
    for keyword, signal in _SIGNAL_KEYWORDS:
        if keyword in raw_text and signal in allowed:
            return signal
    for candidate in (payload.get("signal"), payload.get("suggested_signal")):
        if isinstance(candidate, str) and candidate in allowed:
            return candidate
    return ""


def _as_date(value: Any, fallback: date) -> str | None:
    if value in (None, "", "null"):
        return None
    try:
        return date.fromisoformat(str(value)[:10]).isoformat()
    except ValueError:
        return fallback.isoformat()


def _normalize_facts(facts: dict[str, Any], source_url: str, day: date) -> dict[str, Any]:
    normalized = dict(facts)
    grade = _GRADE_ALIASES.get(str(normalized.get("source_grade", "")).strip().lower(), "C")
    normalized["source_grade"] = grade
    normalized["source_url"] = source_url
    normalized["as_of"] = f"{day.strftime('%Y-%m-%d')}T16:00:00+08:00"
    normalized["event_date"] = _as_date(normalized.get("event_date"), day)
    normalized["effective_date"] = _as_date(normalized.get("effective_date"), day)
    unit = str(normalized.get("unit", ""))
    amount = normalized.get("amount")
    if amount is not None:
        try:
            value = Decimal(str(amount).replace(",", ""))
            upper = unit.strip().upper()
            if "亿" in upper or "億" in upper:
                value *= 10**8
            elif "万" in upper or "萬" in upper:
                value *= 10**4
            elif upper in {"B", "BILLION"}:
                value *= 10**9
            elif upper in {"M", "MILLION"}:
                value *= 10**6
            elif upper in {"K", "THOUSAND"}:
                value *= 10**3
            normalized["amount"] = int(value)
        except (InvalidOperation, ValueError):
            normalized["amount"] = None
    normalized["unit"] = "HKD"
    return normalized


def _normalize_judgment(judgment: dict[str, Any]) -> dict[str, Any]:
    normalized = dict(judgment)
    if normalized.get("direction") not in _DIRECTIONS:
        normalized["direction"] = "待验证"
    if normalized.get("macro_direction") not in _MACRO:
        normalized["macro_direction"] = "pause"
    try:
        normalized["position_cap"] = float(normalized.get("position_cap") or 0.0)
    except (TypeError, ValueError):
        normalized["position_cap"] = 0.0
    try:
        normalized["horizon"] = int(normalized.get("horizon") or 10)
    except (TypeError, ValueError):
        normalized["horizon"] = 10
    normalized["abstain_reason"] = normalized.get("abstain_reason") or None
    normalized["rationale"] = str(normalized.get("rationale") or "")
    return normalized


def _write_snapshot(
    snapshot_dir: Path,
    raw_text: str,
    source_url: str,
    day: date,
) -> tuple[str, Path]:
    digest = hashlib.sha256(raw_text.encode("utf-8")).hexdigest()[:12]
    snapshot_id = f"news-{day.strftime('%Y%m%d')}-{digest}"
    base = snapshot_dir / snapshot_id
    base.mkdir(parents=True, exist_ok=True)
    snapshot_path = base / "snapshot.txt"
    meta_path = base / "snapshot.meta.json"
    if not snapshot_path.exists():
        snapshot_path.write_text(raw_text, encoding="utf-8")
        meta = {
            "url": source_url,
            "fetched_at": datetime.now().astimezone().isoformat(),
            "sha256": hashlib.sha256(raw_text.encode("utf-8")).hexdigest(),
            "encoding": "utf-8",
            "char_count": len(raw_text),
        }
        meta_path.write_text(json.dumps(meta, sort_keys=True), encoding="utf-8")
    return snapshot_id, snapshot_path


def _build_event(
    data: dict[str, Any],
    snapshot_id: str,
    raw_text: str,
    day: date,
    source_url: str,
    model: str,
    run_id: str,
    allowed_signals: set[str],
    directional_grade_set: frozenset[str] = frozenset({"A"}),
    effective_date_signals: frozenset[str] = frozenset(),
    *,
    asset_version: str,
    rule_slices: tuple[dict[str, Any], ...],
    alias_index: dict[str, str],
) -> EventDocument:
    evidence = []
    for item in data.get("evidence", []):
        field = str(item.get("field", "")).split(".")[-1]
        if field not in _EVIDENCE_FIELDS:
            continue
        quote = str(item.get("quote", ""))
        start = raw_text.find(quote)
        if not quote or start < 0:
            raise ValueError("quote_not_in_snapshot")
        parser = "amount_regex_v1" if field == "amount" else "date_iso_v1"
        try:
            if field == "amount":
                parsed_value = _parse_amount(quote)
            else:
                try:
                    parsed_value = _parse_date(quote)
                except ValueError:
                    parsed_value = f"{day.year:04d}-{_parse_month_day(quote)}"
                    parser = "date_month_day_v1"
        except ValueError:
            raise ValueError(f"quote_not_parseable:{field}") from None
        evidence.append(
            {
                "field": field,
                "snapshot_id": snapshot_id,
                "locator": {"char_start": start, "char_end": start + len(quote)},
                "quote": quote,
                "parsed_value": parsed_value,
                "parser": parser,
            }
        )
    raw_subject = dict(data.get("subject") or {})
    subject_type = raw_subject.get("type")
    if subject_type not in _SUBJECT_TYPES:
        raise ValueError("subject_type_invalid")
    subject_code = str(raw_subject.get("code") or "").strip()
    if not subject_code:
        raise ValueError(f"subject_code_missing:{subject_type}")
    if subject_type == "stock":
        normalized_code = subject_code.upper().removesuffix(".HK").strip()
        if not normalized_code.isdigit() or len(normalized_code) > 5:
            raise ValueError("subject_code_invalid:stock")
        subject_code = normalized_code.zfill(5)
    subject = {"type": subject_type, "code": subject_code}
    signal = _normalize_signal(raw_text, data, allowed_signals)
    if not signal:
        raise ValueError("signal_unmapped")
    signal = alias_index.get(signal, signal)
    facts = _normalize_facts(dict(data.get("facts") or {}), source_url, day)
    judgment = _normalize_judgment(dict(data.get("judgment") or {}))
    insufficient = facts["source_grade"] not in directional_grade_set or (
        signal in effective_date_signals and not facts.get("effective_date")
    )
    if insufficient and judgment["direction"] in {"看多", "看空"}:
        judgment["direction"] = "待验证"
        judgment["abstain_reason"] = (
            judgment.get("abstain_reason") or "来源或生效日不足，降级待验证"
        )
        judgment["position_cap"] = 0.0
    event_key = f"{signal}|{subject['code']}|{day.isoformat()}|{source_url}"
    digest = hashlib.sha256(event_key.encode("utf-8")).hexdigest()[:8]
    event_id = f"{signal}|{subject['code']}|{day.strftime('%Y%m%d')}|{digest}"
    effective_date_required = signal in effective_date_signals
    event = EventDocument.model_validate(
        {
            "event_id": event_id,
            "signal": signal,
            "subject": subject,
            "facts": facts,
            "evidence": evidence,
            "judgment": judgment,
            "links": data.get("links", []),
            "unmapped": data.get("unmapped", []),
            "findings": data.get("findings", []),
            "conflicts": data.get("conflicts", []),
            "provenance": {
                "model": model,
                "prompt_hash": hashlib.sha256(SYSTEM_PROMPT.encode("utf-8")).hexdigest()[:12],
                "skill_version": "0.1.0",
                "run_id": run_id,
                "suggested_signal": data.get("suggested_signal"),
                "asset_version": asset_version,
                "rule_id": match_rule_id(
                    signal,
                    judgment["macro_direction"],
                    facts["source_grade"],
                    effective_date_required,
                    rule_slices,
                ),
                "effective_date_required": effective_date_required,
            },
        }
    )
    if conflict_requires_abstain(event.conflicts):
        fields = ", ".join(sorted({item.field for item in event.conflicts}))
        event = event.model_copy(
            update={
                "judgment": event.judgment.model_copy(
                    update={
                        "direction": "待验证",
                        "position_cap": 0.0,
                        "abstain_reason": event.judgment.abstain_reason
                        or f"来源等级相同的冲突待验证：{fields}",
                    }
                )
            }
        )
    return event


async def extract_events(
    raw_text: str,
    source_url: str,
    day: date,
    ontology_path: Path,
    rules_path: Path,
    snapshot_dir: Path,
    output_dir: Path,
    model_identifier: str,
    max_events: int = 5,
    gaps_path: Path | None = None,
) -> ExtractionReport:
    """从原文抽取最多 max_events 条事件；只有过 gate 的事件才落盘。"""
    assets = load_assets(ontology_path, rules_path)
    allowed_signals = set(assets.ontology.signals) | set(assets.ontology.alias_index)
    grade_set = directional_grades(assets.ontology)
    effective_date_signals = assets.ontology.effective_date_signals
    snapshot_id, _ = _write_snapshot(snapshot_dir, raw_text, source_url, day)
    client = _client(model_identifier)
    items = (await call_json_array(client, raw_text, SYSTEM_PROMPT))[:max_events]
    run_id = f"extract-{day.strftime('%Y%m%d')}"
    written: list[str] = []
    errors: list[str] = []
    rejected = 0
    known_event_ids = set(collect_event_ids(output_dir))
    asset_version = asset_version_for(ontology_path)

    for item in items:
        try:
            event = _build_event(
                item,
                snapshot_id,
                raw_text,
                day,
                source_url,
                model_identifier,
                run_id,
                allowed_signals,
                grade_set,
                effective_date_signals,
                asset_version=asset_version,
                rule_slices=assets.rules.slices,
                alias_index=assets.ontology.alias_index,
            )
        except (ValidationError, ValueError, TypeError) as exc:
            rejected += 1
            errors.append(f"event_schema_invalid:{schema_error_detail(exc)}")
            continue
        target = output_dir / day.strftime("%Y-%m-%d") / "stocks"
        target.mkdir(parents=True, exist_ok=True)
        event_path = target / f"{event.event_id.replace('|', '_')}.json"
        if event_path.exists():
            continue
        temp_path = _temp_event(target, event)
        report = validate_event(
            temp_path, snapshot_dir, ontology_path, rules_path, known_event_ids
        )
        if not report.ok:
            rejected += 1
            errors.extend(report.errors)
            temp_path.unlink(missing_ok=True)
            rejected_dir = target / "rejected"
            rejected_dir.mkdir(parents=True, exist_ok=True)
            rejected_path = rejected_dir / event_path.name
            rejected_path.write_text(event.model_dump_json(), encoding="utf-8")
            if gaps_path is not None:
                capture_gaps(rejected_path, report, gaps_path)
            continue
        os.replace(temp_path, event_path)
        known_event_ids.add(event.event_id)
        written.append(str(event_path))

    return ExtractionReport(
        snapshot_id=snapshot_id,
        candidates=len(items),
        accepted=len(written),
        rejected=rejected,
        written=written,
        errors=sorted(set(errors)),
    )


def _temp_event_path(target: Path, event: EventDocument) -> Path:
    return target / f".{event.event_id.replace('|', '_')}.tmp.json"


def _temp_event(target: Path, event: EventDocument) -> Path:
    path = _temp_event_path(target, event)
    path.write_text(event.model_dump_json(), encoding="utf-8")
    return path
