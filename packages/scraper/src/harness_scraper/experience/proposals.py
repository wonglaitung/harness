"""自动提案：把别名缺口转成最小 YAML 补丁（LLM 提案走同一 PatchArtifact 接口）。"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from harness_scraper.experience.gaps import GapRecord


@dataclass(frozen=True)
class PatchArtifact:
    patch_id: str
    gap_id: str
    ontology_text: str
    rules_text: str
    config_text: str


def _read(path: Path) -> dict[str, Any]:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"invalid_asset: {path.name}")
    return data


def propose_alias_patch(
    gap: GapRecord,
    ontology_path: Path,
    rules_path: Path,
    config_path: Path,
) -> PatchArtifact:
    """为目标信号补一条别名；不新建信号、不改规则与配置。"""
    if gap.gap_type != "alias_unmapped" or not gap.observed_alias:
        raise ValueError("unsupported_gap_type")
    ontology = _read(ontology_path)
    signals = ontology.get("signals")
    if not isinstance(signals, dict):
        raise ValueError("ontology_missing_signals")
    spec = signals.get(gap.target_signal)
    if not isinstance(spec, dict):
        raise ValueError("target_signal_missing")
    aliases = spec.get("aliases")
    if not isinstance(aliases, list):
        raise ValueError("signal_missing_aliases")
    if gap.observed_alias not in aliases:
        aliases.append(gap.observed_alias)

    owners: dict[str, str] = {}
    for name, candidate in signals.items():
        for alias in candidate.get("aliases", []):
            if alias in owners:
                raise ValueError(f"alias_conflict: {alias}")
            owners[alias] = name

    return PatchArtifact(
        patch_id=f"patch-{gap.gap_id}",
        gap_id=gap.gap_id,
        ontology_text=yaml.safe_dump(ontology, sort_keys=True, allow_unicode=True),
        rules_text=rules_path.read_text(encoding="utf-8"),
        config_text=config_path.read_text(encoding="utf-8"),
    )
