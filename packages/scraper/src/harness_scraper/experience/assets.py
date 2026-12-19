"""冻结资产的加载与校验：本体别名唯一、规则字段齐备。"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


class AssetError(ValueError):
    """本体或规则文件不合法。"""


@dataclass(frozen=True)
class SignalSpec:
    aliases: tuple[str, ...]
    requires_effective_date: bool


@dataclass(frozen=True)
class Ontology:
    version: int
    signals: dict[str, SignalSpec]
    alias_index: dict[str, str]
    macro_caps: dict[str, float]


@dataclass(frozen=True)
class Rules:
    version: int
    macro_veto_directions: frozenset[str]
    vetoed_directions: frozenset[str]
    directional_grades: frozenset[str]
    required_fields: tuple[str, ...]
    forbid_directional_when_incomplete: frozenset[str]
    enforce_position_cap: bool
    conflict_forbidden: frozenset[str]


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


def _load_ontology(path: Path) -> Ontology:
    data = _read_yaml(path)
    raw_signals = data.get("signals")
    raw_caps = data.get("macro_caps")
    if not isinstance(raw_signals, dict) or not isinstance(raw_caps, dict):
        raise AssetError("ontology_missing_signals_or_caps")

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
        signals[name] = SignalSpec(
            aliases=tuple(aliases),
            requires_effective_date=bool(spec.get("requires_effective_date", False)),
        )

    caps: dict[str, float] = {}
    for name, cap in sorted(raw_caps.items()):
        if isinstance(cap, bool) or not isinstance(cap, (int, float)) or not 0 <= cap <= 1:
            raise AssetError(f"invalid_macro_cap: {name}")
        caps[name] = float(cap)
    if not caps:
        raise AssetError("ontology_missing_macro_caps")

    return Ontology(
        version=int(data.get("version", 0)),
        signals=signals,
        alias_index=alias_owner,
        macro_caps=caps,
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


def _load_rules(path: Path) -> Rules:
    data = _read_yaml(path)
    veto = _require_block(data, "macro_veto")
    grade = _require_block(data, "source_gate")
    executable = _require_block(data, "executability")
    cap = _require_block(data, "position_cap")
    conflict = _require_block(data, "conflict_gate")
    examples = _require_block(data, "examples")
    if not _require_list(examples, "negative") or not _require_list(examples, "positive"):
        raise AssetError("rules_missing_examples")

    conflict_forbidden: frozenset[str] = frozenset()
    if conflict.get("when_conflicts"):
        conflict_forbidden = frozenset(_require_list(conflict, "forbid_directions"))
    return Rules(
        version=int(data.get("version", 0)),
        macro_veto_directions=frozenset(_require_list(veto, "macro_directions")),
        vetoed_directions=frozenset(_require_list(veto, "forbid_directions")),
        directional_grades=frozenset(_require_list(grade, "allowed_grades_for_directional")),
        required_fields=tuple(_require_list(executable, "required_fields")),
        forbid_directional_when_incomplete=frozenset(
            _require_list(executable, "forbid_directions")
        ),
        enforce_position_cap=bool(cap.get("enforce", False)),
        conflict_forbidden=conflict_forbidden,
    )


def load_assets(ontology_path: Path, rules_path: Path) -> Assets:
    """加载并交叉校验本体与规则；别名冲突或字段缺失即硬失败。"""
    assets = Assets(ontology=_load_ontology(ontology_path), rules=_load_rules(rules_path))
    for cap_name in assets.rules.macro_veto_directions:
        if cap_name not in assets.ontology.macro_caps:
            raise AssetError(f"rule_macro_cap_missing: {cap_name}")
    return assets
