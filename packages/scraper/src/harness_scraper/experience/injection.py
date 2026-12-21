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

    nodes = ontology.get("nodes", {})
    conditions = nodes.get("conditions", {})
    transmissions = nodes.get("transmissions", {})
    effective_conditions = {
        name for name, spec in conditions.items() if spec.get("kind") == "required_effective_date"
    }
    effective_signals = {
        rel.get("from", "").split(".", 1)[-1]
        for rel in ontology.get("relations", [])
        if rel.get("type") == "requires"
        and rel.get("to", "").split(".", 1)[-1] in effective_conditions
    }
    transmission_by_signal: dict[str, list[str]] = {}
    for rel in ontology.get("relations", []):
        if rel.get("type") != "transmits_via":
            continue
        signal = rel.get("from", "").split(".", 1)[-1]
        name = rel.get("to", "").split(".", 1)[-1]
        transmission_by_signal.setdefault(signal, []).append(name)
    lines = ["## 本体与规则资产（必须遵守）", "信号及别名："]
    for signal, spec in sorted(ontology.get("signals", {}).items()):
        aliases = ", ".join(spec.get("aliases", []))
        suffix = " [需生效日]" if signal in effective_signals else ""
        chains = [
            "→".join(transmissions.get(name, {}).get("chain", []))
            for name in transmission_by_signal.get(signal, [])
        ]
        if chains:
            suffix += f" [传导: {'; '.join(chains)}]"
        lines.append(f"- {signal}: {aliases}{suffix}")
    caps = ", ".join(
        f"{key}={value}" for key, value in sorted(ontology.get("macro_caps", {}).items())
    )
    lines.append(f"宏观仓位上限：{caps}")
    constraints: list[str] = []
    for _name, spec in sorted(conditions.items()):
        kind = spec.get("kind")
        if kind == "macro_veto":
            constraints.append(
                f"宏观否决 {spec.get('macro_directions')} 禁止 {spec.get('forbid_directions')}"
            )
        elif kind == "source_grade":
            constraints.append(
                f"方向判断来源等级限 {spec.get('allowed_grades_for_directional')}"
            )
        elif kind == "required_fields":
            constraints.append(f"方向判断需字段 {spec.get('required_fields')}")
        elif kind == "position_cap":
            constraints.append("仓位不得超过宏观上限")
        elif kind == "conflict":
            constraints.append(f"来源冲突时禁止 {spec.get('forbid_directions')}")
        elif kind == "required_effective_date":
            constraints.append(f"缺生效日禁止 {spec.get('forbid_directions')}")
    lines.append("约束：" + "；".join(constraints) + "；字段必须有原文证据，无证据不得输出事件。")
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
