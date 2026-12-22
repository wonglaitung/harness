"""冻结资产的加载与校验：节点、关系、约束、别名唯一。"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

import yaml


class AssetError(ValueError):
    """本体或规则文件不合法。"""


_KIND_KEYS = {
    "macro_veto": ("macro_directions", "forbid_directions"),
    "source_grade": ("allowed_grades_for_directional",),
    "required_fields": ("required_fields", "forbid_directions"),
    "position_cap": ("enforce",),
    "conflict": ("forbid_directions",),
    "required_effective_date": ("forbid_directions",),
}


@dataclass(frozen=True)
class ConditionSpec:
    name: str
    kind: str
    params: dict[str, Any]


@dataclass(frozen=True)
class SignalSpec:
    aliases: tuple[str, ...]


@dataclass(frozen=True)
class Ontology:
    version: int
    signals: dict[str, SignalSpec]
    alias_index: dict[str, str]
    conditions: dict[str, ConditionSpec]
    transmissions: dict[str, dict[str, Any]]
    invalidators: dict[str, dict[str, Any]]
    outcomes: dict[str, dict[str, Any]]
    requires_by_signal: dict[str, tuple[str, ...]]
    transmits_via: dict[str, tuple[str, ...]]
    invalidated_by: dict[str, tuple[str, ...]]
    observed_in: dict[str, tuple[str, ...]]
    macro_caps: dict[str, float]
    effective_date_signals: frozenset[str]


@dataclass(frozen=True)
class Rules:
    version: int
    prompt: dict[str, str]
    examples: dict[str, list[str]]
    experience: dict[str, Any]
    slices: tuple[dict[str, Any], ...]


@dataclass(frozen=True)
class Assets:
    ontology: Ontology
    rules: Rules


def _read_yaml(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise AssetError(f"asset_not_found: {path.name}")
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise AssetError(f"invalid_yaml: {path.name}: {exc.__class__.__name__}") from exc
    if not isinstance(data, dict):
        raise AssetError(f"invalid_asset: {path.name}")
    return data


def _load_conditions(raw_nodes: dict[str, Any]) -> dict[str, ConditionSpec]:
    raw_conditions = raw_nodes.get("conditions")
    if not isinstance(raw_conditions, dict):
        raise AssetError("ontology_missing_conditions")
    conditions: dict[str, ConditionSpec] = {}
    for name, spec in sorted(raw_conditions.items()):
        if not isinstance(spec, dict):
            raise AssetError(f"invalid_condition: {name}")
        kind = spec.get("kind")
        if not isinstance(kind, str) or kind not in _KIND_KEYS:
            raise AssetError(f"unknown_condition_kind: {name}:{kind}")
        for key in _KIND_KEYS[kind]:
            if key not in spec:
                raise AssetError(f"condition_missing_{key}: {name}")
        for key in (
            "macro_directions",
            "forbid_directions",
            "allowed_grades_for_directional",
            "required_fields",
        ):
            if key in spec:
                value = spec[key]
                if (
                    not isinstance(value, list)
                    or not value
                    or not all(isinstance(item, str) and item for item in value)
                ):
                    raise AssetError(f"condition_invalid_{key}: {name}")
        if "enforce" in spec and not isinstance(spec["enforce"], bool):
            raise AssetError(f"condition_invalid_enforce: {name}")
        conditions[name] = ConditionSpec(name=name, kind=str(kind), params=dict(spec))
    return conditions


def _parse_node_map(raw_nodes: dict[str, Any], key: str) -> dict[str, dict[str, Any]]:
    value = raw_nodes.get(key)
    if not isinstance(value, dict):
        raise AssetError(f"ontology_missing_{key}")
    result: dict[str, dict[str, Any]] = {}
    for name, spec in sorted(value.items()):
        if not isinstance(spec, dict):
            raise AssetError(f"invalid_{key}: {name}")
        result[name] = dict(spec)
    return result


def _load_relations(
    data: dict[str, Any],
    signals: dict[str, SignalSpec],
    conditions: dict[str, ConditionSpec],
    transmissions: dict[str, dict[str, Any]],
    invalidators: dict[str, dict[str, Any]],
    outcomes: dict[str, dict[str, Any]],
) -> tuple[
    dict[str, tuple[str, ...]],
    dict[str, tuple[str, ...]],
    dict[str, tuple[str, ...]],
    dict[str, tuple[str, ...]],
]:
    raw_relations = data.get("relations")
    if not isinstance(raw_relations, list):
        raise AssetError("ontology_missing_relations")
    requires: dict[str, list[str]] = {}
    transmits: dict[str, list[str]] = {}
    invalidated: dict[str, list[str]] = {}
    observed: dict[str, list[str]] = {}
    for item in raw_relations:
        if not isinstance(item, dict):
            raise AssetError("invalid_relation")
        relation_type = item.get("type")
        source = item.get("from")
        target = item.get("to")
        if (
            not isinstance(relation_type, str)
            or not isinstance(source, str)
            or not isinstance(target, str)
        ):
            raise AssetError("invalid_relation_fields")
        if not source.startswith("signal."):
            raise AssetError(f"relation_source_not_signal: {source}")
        signal = source.split(".", 1)[1]
        if signal not in signals:
            raise AssetError(f"relation_unknown_signal: {signal}")
        if relation_type == "requires":
            if not target.startswith("condition."):
                raise AssetError(f"relation_target_not_condition: {target}")
            condition = target.split(".", 1)[1]
            if condition not in conditions:
                raise AssetError(f"relation_unknown_condition: {condition}")
            requires.setdefault(signal, []).append(condition)
        elif relation_type == "transmits_via":
            if not target.startswith("transmission."):
                raise AssetError(f"relation_target_not_transmission: {target}")
            name = target.split(".", 1)[1]
            if name not in transmissions:
                raise AssetError(f"relation_unknown_transmission: {name}")
            transmits.setdefault(signal, []).append(name)
        elif relation_type == "invalidated_by":
            if not target.startswith("invalidator."):
                raise AssetError(f"relation_target_not_invalidator: {target}")
            name = target.split(".", 1)[1]
            if name not in invalidators:
                raise AssetError(f"relation_unknown_invalidator: {name}")
            invalidated.setdefault(signal, []).append(name)
        elif relation_type == "observed_in":
            if not target.startswith("outcome."):
                raise AssetError(f"relation_target_not_outcome: {target}")
            name = target.split(".", 1)[1]
            if name not in outcomes:
                raise AssetError(f"relation_unknown_outcome: {name}")
            observed.setdefault(signal, []).append(name)
        else:
            raise AssetError(f"unknown_relation_type: {relation_type}")
    for signal in signals:
        if signal not in requires:
            raise AssetError(f"signal_missing_requires: {signal}")
        if signal not in transmits:
            raise AssetError(f"signal_missing_transmission: {signal}")
    return (
        {key: tuple(value) for key, value in requires.items()},
        {key: tuple(value) for key, value in transmits.items()},
        {key: tuple(value) for key, value in invalidated.items()},
        {key: tuple(value) for key, value in observed.items()},
    )


def _load_ontology(path: Path) -> Ontology:
    data = _read_yaml(path)
    raw_signals = data.get("signals")
    raw_caps = data.get("macro_caps")
    raw_nodes = data.get("nodes")
    if not isinstance(raw_signals, dict) or not isinstance(raw_caps, dict):
        raise AssetError("ontology_missing_signals_or_caps")
    if not isinstance(raw_nodes, dict):
        raise AssetError("ontology_missing_nodes")

    signals: dict[str, SignalSpec] = {}
    alias_owner: dict[str, str] = {}
    for name, spec in sorted(raw_signals.items()):
        if not isinstance(spec, dict):
            raise AssetError(f"invalid_signal: {name}")
        aliases = spec.get("aliases")
        if not isinstance(aliases, list) or not aliases:
            raise AssetError(f"signal_missing_aliases: {name}")
        for alias in aliases:
            if not isinstance(alias, str) or not alias:
                raise AssetError(f"invalid_alias: {name}")
            if alias in alias_owner:
                raise AssetError(f"alias_conflict: {alias}")
            alias_owner[alias] = name
        signals[name] = SignalSpec(aliases=tuple(aliases))

    caps: dict[str, float] = {}
    for name, cap in sorted(raw_caps.items()):
        if isinstance(cap, bool) or not isinstance(cap, (int, float)) or not 0 <= cap <= 1:
            raise AssetError(f"invalid_macro_cap: {name}")
        caps[name] = float(cap)
    if not caps:
        raise AssetError("ontology_missing_macro_caps")

    conditions = _load_conditions(raw_nodes)
    transmissions = _parse_node_map(raw_nodes, "transmissions")
    for name, spec in sorted(transmissions.items()):
        chain = spec.get("chain")
        if (
            not isinstance(chain, list)
            or len(chain) < 2
            or not all(isinstance(item, str) and item for item in chain)
        ):
            raise AssetError(f"transmission_invalid_chain: {name}")
        logic = spec.get("logic")
        if not isinstance(logic, str) or not logic:
            raise AssetError(f"transmission_invalid_logic: {name}")
    invalidators = _parse_node_map(raw_nodes, "invalidators")
    outcomes = _parse_node_map(raw_nodes, "outcomes")
    requires, transmits, invalidated, observed = _load_relations(
        data, signals, conditions, transmissions, invalidators, outcomes
    )
    effective_date_signals = frozenset(
        signal
        for signal, condition_names in requires.items()
        if any(conditions[name].kind == "required_effective_date" for name in condition_names)
    )
    return Ontology(
        version=int(data.get("version", 0)),
        signals=signals,
        alias_index=alias_owner,
        conditions=conditions,
        transmissions=transmissions,
        invalidators=invalidators,
        outcomes=outcomes,
        requires_by_signal=requires,
        transmits_via=transmits,
        invalidated_by=invalidated,
        observed_in=observed,
        macro_caps=caps,
        effective_date_signals=effective_date_signals,
    )


def _require_block(data: dict[str, Any], key: str) -> dict[str, Any]:
    value = data.get(key)
    if not isinstance(value, dict):
        raise AssetError(f"rules_missing_{key}")
    return value


def _require_list(block: dict[str, Any], key: str) -> list[Any]:
    value = block.get(key)
    if not isinstance(value, list):
        raise AssetError(f"rules_invalid_{key}")
    return value


_SLICE_VALUES: dict[str, set[str]] = {
    "macro_direction": {"hike_unended", "pause", "cut_cycle"},
    "source_grade": {"A", "B", "C"},
}
_SLICE_KEYS = set(_SLICE_VALUES) | {"effective_date_required"}


def _load_slices(data: dict[str, Any]) -> tuple[dict[str, Any], ...]:
    raw = data.get("slices")
    if not isinstance(raw, list) or not raw:
        raise AssetError("rules_invalid_slices")
    result: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in raw:
        if not isinstance(item, dict):
            raise AssetError("rules_invalid_slice")
        slice_id = item.get("id")
        signal = item.get("signal")
        when = item.get("when")
        if not isinstance(slice_id, str) or not slice_id or slice_id in seen:
            raise AssetError("rules_invalid_slice_id")
        seen.add(slice_id)
        if not isinstance(signal, str) or not signal:
            raise AssetError(f"rules_invalid_slice_signal: {slice_id}")
        if not isinstance(when, dict) or not when:
            raise AssetError(f"rules_invalid_slice_when: {slice_id}")
        normalized: dict[str, Any] = {}
        for key, value in when.items():
            if key not in _SLICE_KEYS:
                raise AssetError(f"rules_invalid_slice_axis: {slice_id}:{key}")
            if key == "effective_date_required":
                if not isinstance(value, bool):
                    raise AssetError(f"rules_invalid_slice_when: {slice_id}:{key}")
                normalized[key] = value
                continue
            if (
                not isinstance(value, list)
                or not value
                or not all(isinstance(entry, str) and entry for entry in value)
                or any(entry not in _SLICE_VALUES[key] for entry in value)
            ):
                raise AssetError(f"rules_invalid_slice_when: {slice_id}:{key}")
            normalized[key] = tuple(value)
        result.append({"id": slice_id, "signal": signal, "when": normalized})
    return tuple(result)


def _load_rules(path: Path) -> Rules:
    data = _read_yaml(path)
    prompt = _require_block(data, "prompt")
    for key in ("observed", "false_positive", "check"):
        if not isinstance(prompt.get(key), str) or not prompt[key]:
            raise AssetError(f"rules_invalid_prompt_{key}")
    examples = _require_block(data, "examples")
    positive = _require_list(examples, "positive")
    negative = _require_list(examples, "negative")
    if not positive or not negative:
        raise AssetError("rules_missing_examples")
    experience = _require_block(data, "experience")
    window = experience.get("sample_window")
    if (
        not isinstance(window, list)
        or len(window) != 2
        or not all(isinstance(item, (str, date)) for item in window)
        or any(isinstance(item, date) and type(item) is not date for item in window)
    ):
        raise AssetError("rules_invalid_experience_sample_window")
    try:
        start, end = (
            date.fromisoformat(item) if isinstance(item, str) else item for item in window
        )
    except ValueError:
        raise AssetError("rules_invalid_experience_sample_window") from None
    if start > end:
        raise AssetError("rules_invalid_experience_sample_window")
    count = experience.get("sample_count")
    if isinstance(count, bool) or not isinstance(count, int) or count < 0:
        raise AssetError("rules_invalid_experience_sample_count")
    for key in ("source", "metric_spec"):
        value = experience.get(key)
        if not isinstance(value, str) or not value.strip():
            raise AssetError(f"rules_invalid_experience_{key}")
    if "status" in experience and (
        not isinstance(experience["status"], str) or not experience["status"].strip()
    ):
        raise AssetError("rules_invalid_experience_status")
    slices = _load_slices(data)
    return Rules(
        version=int(data.get("version", 0)),
        prompt={key: str(prompt[key]) for key in ("observed", "false_positive", "check")},
        examples={
            "positive": [str(item) for item in positive],
            "negative": [str(item) for item in negative],
        },
        experience=dict(experience),
        slices=slices,
    )


def match_rule_id(
    signal: str,
    macro_direction: str,
    source_grade: str,
    effective_date_required: bool,
    slices: tuple[dict[str, Any], ...],
) -> str:
    """按预注册切片首个匹配返回 rule_id；否则返回父信号规则 ID。"""
    for item in slices:
        if item["signal"] != signal:
            continue
        when = item["when"]
        if "macro_direction" in when and macro_direction not in when["macro_direction"]:
            continue
        if "source_grade" in when and source_grade not in when["source_grade"]:
            continue
        if (
            "effective_date_required" in when
            and effective_date_required != when["effective_date_required"]
        ):
            continue
        return str(item["id"])
    return f"signal:{signal}"


def directional_grades(ontology: Ontology) -> frozenset[str]:
    """从本体 source_grade 条件汇总允许看多/看空的来源等级。"""
    grades: set[str] = set()
    for condition in ontology.conditions.values():
        if condition.kind == "source_grade":
            for grade in condition.params["allowed_grades_for_directional"]:
                grades.add(str(grade))
    return frozenset(grades)


def load_assets(ontology_path: Path, rules_path: Path) -> Assets:
    """加载并交叉校验本体与规则；关系引用、别名冲突或字段缺失即硬失败。"""
    ontology = _load_ontology(ontology_path)
    rules = _load_rules(rules_path)
    for condition in ontology.conditions.values():
        if condition.kind == "macro_veto":
            for macro in condition.params["macro_directions"]:
                if macro not in ontology.macro_caps:
                    raise AssetError(f"rule_macro_cap_missing: {macro}")
    for item in rules.slices:
        if item["signal"] not in ontology.signals:
            raise AssetError(f"rule_slice_unknown_signal: {item['id']}")
    return Assets(ontology=ontology, rules=rules)
