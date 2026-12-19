"""把本体/规则 YAML 投影为紧凑生成提示词，并给出资产 digest。"""

from __future__ import annotations

import hashlib
from pathlib import Path

import yaml


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_asset_prompt(ontology_path: Path, rules_path: Path) -> tuple[str, dict[str, str]]:
    """生成时约束：只读资产，不改资产；资产保持单一可信源。"""
    ontology = yaml.safe_load(ontology_path.read_text(encoding="utf-8"))
    rules = yaml.safe_load(rules_path.read_text(encoding="utf-8"))

    lines = ["## 本体与规则资产（必须遵守）", "信号及别名："]
    for signal, spec in sorted(ontology.get("signals", {}).items()):
        aliases = ", ".join(spec.get("aliases", []))
        suffix = " [需生效日]" if spec.get("requires_effective_date") else ""
        lines.append(f"- {signal}: {aliases}{suffix}")
    caps = ", ".join(
        f"{key}={value}" for key, value in sorted(ontology.get("macro_caps", {}).items())
    )
    lines.append(f"宏观仓位上限：{caps}")
    lines.append(
        "约束：宏观否决命中不得看多；B/C 级来源必须降级待验证；仓位不得超过上限；"
        "字段必须有原文证据；无证据不得输出事件。"
    )
    prompt = rules.get("prompt", {})
    lines.append(
        f"误报提示：{prompt.get('observed', '')} / "
        f"{prompt.get('false_positive', '')} / {prompt.get('check', '')}"
    )
    negative = rules.get("examples", {}).get("negative", [])
    lines.append(f"负例：{', '.join(negative)}")

    projection = "\n".join(lines)
    digest = {
        "ontology": _digest(ontology_path),
        "rules": _digest(rules_path),
        "projection": hashlib.sha256(projection.encode("utf-8")).hexdigest(),
    }
    return projection, digest
