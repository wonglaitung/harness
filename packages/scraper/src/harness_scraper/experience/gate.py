"""确定性三维闸门：格式维、事实维、逻辑维。不调用 LLM，不依赖当前时间。"""

from __future__ import annotations

import hashlib
import json
import re
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from harness_scraper.experience.assets import AssetError, Assets, ConditionSpec, load_assets
from harness_scraper.experience.models import EventDocument, GateCheck, GateReport, SnapshotMeta

_AMOUNT_PATTERN = re.compile(r"(\d+(?:\.\d+)?)\s*(亿|万)?港元")
_DATE_PATTERN = re.compile(r"(\d{4})-(\d{2})-(\d{2})|(?:(\d{4})年(\d{1,2})月(\d{1,2})日)")
_FACT_FIELDS = (
    "event_date",
    "effective_date",
    "amount",
    "unit",
    "source_grade",
    "source_url",
    "as_of",
)


def _check(check_id: str, passed: bool, detail: str) -> GateCheck:
    return GateCheck(id=check_id, passed=passed, detail=detail)


def _report(
    checks: list[GateCheck],
    errors: list[str],
    warnings: list[str] | None = None,
) -> GateReport:
    ordered = sorted(checks, key=lambda item: item.id)
    all_errors = set(errors)
    for item in ordered:
        if not item.passed:
            all_errors.update(part for part in item.detail.split(",") if part)
    return GateReport(
        ok=not all_errors,
        checks=ordered,
        errors=sorted(all_errors),
        warnings=sorted(warnings or []),
    )


def _failed(checks: list[GateCheck], errors: list[str]) -> GateReport:
    return _report(checks, errors)


def _parse_amount(text: str) -> int:
    match = _AMOUNT_PATTERN.search(text)
    if match is None:
        raise ValueError("amount_not_found")
    value = Decimal(match.group(1))
    multiplier = {"亿": 10**8, "万": 10**4, None: 1}[match.group(2)]
    return int(value * multiplier)


def _parse_date(text: str) -> str:
    match = _DATE_PATTERN.search(text)
    if match is None:
        raise ValueError("date_not_found")
    if match.group(1):
        return f"{match.group(1)}-{match.group(2)}-{match.group(3)}"
    return f"{int(match.group(4)):04d}-{int(match.group(5)):02d}-{int(match.group(6)):02d}"


def _parse_text(text: str) -> str:
    return text


_PARSERS = {
    "amount_regex_v1": _parse_amount,
    "date_iso_v1": _parse_date,
    "text_exact_v1": _parse_text,
}


def _fact_value(event: EventDocument, field: str) -> Any:
    return getattr(event.facts, field)


def _load_snapshot(snapshot_id: str, snapshot_dir: Path) -> tuple[str | None, GateCheck]:
    base = snapshot_dir / snapshot_id
    snapshot_path = base / "snapshot.txt"
    meta_path = base / "snapshot.meta.json"
    if not snapshot_path.is_file() or not meta_path.is_file():
        return None, _check("FACT_SNAPSHOT", False, "snapshot_missing")
    try:
        raw = snapshot_path.read_bytes()
        meta = SnapshotMeta.model_validate(json.loads(meta_path.read_text(encoding="utf-8")))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValidationError):
        return None, _check("FACT_SNAPSHOT", False, "snapshot_unreadable")
    if hashlib.sha256(raw).hexdigest() != meta.sha256:
        return None, _check("FACT_SNAPSHOT", False, "snapshot_hash_mismatch")
    try:
        text = raw.decode(meta.encoding)
    except (UnicodeDecodeError, LookupError):
        return None, _check("FACT_SNAPSHOT", False, "snapshot_decode_failed")
    if len(text) != meta.char_count:
        return None, _check("FACT_SNAPSHOT", False, "snapshot_char_count_mismatch")
    return text, _check("FACT_SNAPSHOT", True, "ok")


def _check_evidence(event: EventDocument, snapshot: str, snapshot_id: str) -> list[GateCheck]:
    errors: list[str] = []
    for item in event.evidence:
        if item.snapshot_id != snapshot_id:
            errors.append("evidence_snapshot_id_mismatch")
        locator = item.locator
        if not 0 <= locator.char_start < locator.char_end <= len(snapshot):
            errors.append("evidence_locator_out_of_bounds")
            continue
        if snapshot[locator.char_start : locator.char_end] != item.quote:
            errors.append("evidence_quote_mismatch")
        if item.field not in _FACT_FIELDS:
            errors.append("evidence_field_unknown")
            continue
        try:
            parsed = _PARSERS[item.parser](item.quote)
        except (ValueError, InvalidOperation):
            errors.append("evidence_parse_failed")
            continue
        declared = item.parsed_value
        if type(declared) is not type(parsed) or declared != parsed:
            errors.append("evidence_declared_value_mismatch")
        actual = _fact_value(event, item.field)
        if type(parsed) is not type(actual) or parsed != actual:
            errors.append("evidence_value_mismatch")
    if not event.evidence:
        errors.append("evidence_empty")
    if errors:
        return [_check("FACT_EVIDENCE", False, ",".join(sorted(set(errors))))]
    return [_check("FACT_EVIDENCE", True, "ok")]


def _str_set(value: Any) -> set[str]:
    if not isinstance(value, (list, tuple, set)):
        return set()
    return {str(item) for item in value}


def _eval_condition(condition: ConditionSpec, event: EventDocument, assets: Assets) -> list[str]:
    params = condition.params
    direction = event.judgment.direction
    errors: list[str] = []
    if condition.kind == "macro_veto":
        if (
            event.judgment.macro_direction in _str_set(params["macro_directions"])
            and direction in _str_set(params["forbid_directions"])
        ):
            errors.append("macro_veto")
    elif condition.kind == "source_grade":
        if direction in {"看多", "看空"} and event.facts.source_grade not in _str_set(
            params["allowed_grades_for_directional"]
        ):
            errors.append("source_grade_downgrade")
    elif condition.kind == "required_fields":
        if direction in _str_set(params["forbid_directions"]):
            missing = [
                field
                for field in params["required_fields"]
                if _fact_value(event, field) in (None, "")
            ]
            if missing:
                errors.append("executability_incomplete")
    elif condition.kind == "position_cap":
        if params.get("enforce"):
            cap = assets.ontology.macro_caps.get(event.judgment.macro_direction)
            if cap is not None and event.judgment.position_cap > cap:
                errors.append("position_cap_exceeded")
    elif condition.kind == "conflict":
        if event.conflicts and direction in _str_set(params["forbid_directions"]):
            errors.append("unresolved_conflict")
    elif (
        condition.kind == "required_effective_date"
        and direction in _str_set(params["forbid_directions"])
        and event.facts.effective_date is None
    ):
        errors.append("missing_effective_date")
    return errors


def _check_logic(event: EventDocument, assets: Assets) -> GateCheck:
    errors: list[str] = []
    canonical = assets.ontology.alias_index.get(event.signal, event.signal)
    if canonical not in assets.ontology.signals:
        errors.append("unknown_signal")
    else:
        for name in assets.ontology.requires_by_signal.get(canonical, ()):
            errors.extend(_eval_condition(assets.ontology.conditions[name], event, assets))
    abstaining = {"观望", "待验证"}
    if event.judgment.direction in abstaining and not event.judgment.abstain_reason:
        errors.append("abstain_reason_missing")
    if len(set(event.links)) != len(event.links) or any(not link for link in event.links):
        errors.append("invalid_links")
    if errors:
        return _check("LOGIC_RULES", False, ",".join(sorted(set(errors))))
    return _check("LOGIC_RULES", True, "ok")


def validate_event(
    event_path: Path,
    snapshot_dir: Path,
    ontology_path: Path,
    rules_path: Path,
) -> GateReport:
    """校验一份事件 JSON；相同输入恒返回相同报告。"""
    try:
        event = EventDocument.model_validate(json.loads(event_path.read_text(encoding="utf-8")))
        checks = [_check("FORMAT_SCHEMA", True, "ok")]
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return _failed([], ["format_unreadable"])
    except ValidationError as exc:
        errors = [
            f"format_invalid:{'.'.join(str(part) for part in item['loc'])}:{item['type']}"
            for item in exc.errors()
        ]
        return _failed([_check("FORMAT_SCHEMA", False, "invalid")], errors)

    try:
        assets = load_assets(ontology_path, rules_path)
        checks.append(_check("FORMAT_ASSETS", True, "ok"))
    except AssetError as exc:
        return _failed(checks + [_check("FORMAT_ASSETS", False, "invalid")], [str(exc)])

    snapshot_id = event.evidence[0].snapshot_id if event.evidence else ""
    snapshot, snapshot_check = _load_snapshot(snapshot_id, snapshot_dir)
    checks.append(snapshot_check)
    if snapshot is None:
        return _failed(checks, [])
    checks.extend(_check_evidence(event, snapshot, snapshot_id))
    checks.append(_check_logic(event, assets))

    warnings = []
    if event.unmapped:
        warnings.append(f"unmapped:{len(event.unmapped)}")
    if event.findings:
        warnings.append(f"findings:{len(event.findings)}")
    return _report(checks, [], warnings)
