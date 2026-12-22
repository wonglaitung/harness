"""静态看板：把账本、一致性、gate 日志与缺口池汇总成 Markdown（不参与裁决）。"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from pydantic import ValidationError

from harness_scraper.experience.acceptance import summarize_acceptance
from harness_scraper.experience.config import load_gate_config
from harness_scraper.experience.evalsets import EvalSample, split_eval_sets
from harness_scraper.experience.gaps import GapRecord
from harness_scraper.experience.ledger import LabelRecord
from harness_scraper.experience.metrics import compute_metrics
from harness_scraper.experience.stats import load_experience_stats


def _jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    records = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        data = json.loads(line)
        if isinstance(data, dict):
            records.append(data)
    return records


def render_dashboard(
    ledger_path: Path,
    config_path: Path,
    consistency_path: Path | None = None,
    gate_log_path: Path | None = None,
    gaps_path: Path | None = None,
    bundle_root: Path | None = None,
    stats_path: Path | None = None,
    metrics_path: Path | None = None,
) -> str:
    """生成可重复运行的 Markdown 看板；所有数据只读取、不修改。"""
    config = load_gate_config(config_path)
    records = [
        LabelRecord.model_validate(item)
        for item in _jsonl(ledger_path)
    ]
    records.sort(key=lambda item: item.event_id)
    cutoff = max((item.as_of for item in records), default=None)

    consistency = None
    if consistency_path and consistency_path.exists():
        consistency = json.loads(consistency_path.read_text(encoding="utf-8"))
    score = float(consistency["S"]) if consistency and "S" in consistency else None

    samples = [
        EvalSample(item.event_id, item.as_of, item.signal, item.source_grade) for item in records
    ]
    audit_ids = set(split_eval_sets(samples, config).audit_ids)
    audit_records = [item for item in records if item.event_id in audit_ids]
    reported = [item for item in records if item.event_id not in audit_ids]
    metrics = compute_metrics(reported, config, consistency=score)
    audit = compute_metrics(audit_records, config, candidates=len(audit_records))

    lines = [
        "# 经验飞轮看板",
        "",
        f"- 数据截止：{cutoff.isoformat() if cutoff else '无数据'}",
        f"- 配置版本：v{config.version}",
        "",
        "## 晋升指标（审计集已排除）",
        "",
        "| 项 | 值 |",
        "|---|---|",
        "| valid / abstain / invalid | "
        f"{metrics.counts.valid} / {metrics.counts.abstain} / {metrics.counts.invalid} |",
        f"| 候选集 / 方向分母 | {metrics.counts.candidates} / {metrics.counts.directional} |",
        f"| 命中 / 逆行 | {metrics.counts.hits} / {metrics.counts.adverses} |",
        f"| C 有效覆盖率 | {metrics.coverage:.4f} |",
        f"| E 分类完整率 | {metrics.completeness:.4f} |",
        f"| B 弃权率 | {metrics.abstention:.4f} |",
        f"| invalid 率 | {metrics.invalid_rate:.4f} |",
        f"| A 命中率 | {metrics.A:.4f} |",
        f"| F 逆行/不可评测率 | {metrics.F:.4f} |",
        f"| R 超额收益均值 | {metrics.R:.4f} |",
        f"| S 结构化一致率 | {score if score is not None else '未提供'} |",
        f"| Q 组合分 | {metrics.score if metrics.score is not None else '未提供'} |",
        f"| M 样本构成漂移 | {metrics.mix_drift:.4f} |",
        "",
        "## 最终审计集（只报告，不参与判定）",
        "",
        f"- 事件数：{len(audit_ids)}",
        f"- A / F / R：{audit.A:.4f} / {audit.F:.4f} / {audit.R:.4f}",
        "",
        "## 跨模型一致性",
        "",
    ]
    if consistency:
        lines += [
            f"- S：{consistency.get('S')}",
            f"- 样本 / 匹配：{consistency.get('fixtures')} / {consistency.get('matched')}",
            f"- 不一致项：{', '.join(consistency.get('mismatches', [])) or '无'}",
            f"- 缺失模型项：{', '.join(consistency.get('missing', [])) or '无'}",
        ]
    else:
        lines.append("- 未提供一致性报告")
    lines.append("")

    gate_events = _jsonl(gate_log_path) if gate_log_path else []
    decisions = Counter(str(item.get("decision", "")) for item in gate_events)
    error_codes: Counter[str] = Counter()
    for item in gate_events:
        for code in item.get("error_codes", []):
            error_codes[str(code)] += 1
    lines += [
        "## gate 事件",
        "",
        f"- 记录数：{len(gate_events)}；判定：{dict(sorted(decisions.items()))}",
        f"- 错误码：{dict(sorted(error_codes.items()))}",
        "",
    ]

    gaps: list[GapRecord] = []
    if gaps_path and gaps_path.exists():
        try:
            gaps = [GapRecord.model_validate(item) for item in _jsonl(gaps_path)]
        except ValidationError:
            gaps = []
    gap_counts = Counter((item.gap_type, item.status) for item in gaps)
    open_total = sum(count for (_, status), count in gap_counts.items() if status == "open")
    gap_summary = dict(
        sorted((f"{kind}/{status}", count) for (kind, status), count in gap_counts.items())
    )
    lines += [
        "## 缺口池",
        "",
        f"- 未处理：{open_total}",
        f"- 分类：{gap_summary}",
        "",
    ]

    stats = load_experience_stats(stats_path) if stats_path else None
    lines += ["## 经验统计（可观测，不裁决）", ""]
    if stats:
        for item in sorted(
            stats.get("signals", []),
            key=lambda row: (row.get("signal", ""), row.get("source", "")),
        ):
            lines.append(
                f"- {item.get('signal')} [{item.get('source')}]：{item.get('status')} / "
                f"样本 {item.get('sample_count')}（有效 {item.get('valid_count')} / "
                f"弃权 {item.get('abstain_count', 0)} / 无效 {item.get('invalid_count', 0)}）/ "
                f"A {item.get('A', 0):.4f} / F {item.get('F', 0):.4f} / "
                f"R {item.get('R', 0):.4f} / 权重 {item.get('weight', 0):.4f}"
            )
    else:
        lines.append("- 未提供经验统计")
    lines.append("")

    lines += ["## 规则切片经验（observing，不参与裁决）", ""]
    rules = stats.get("rules", []) if stats else []
    if rules:
        for item in sorted(rules, key=lambda row: str(row.get("rule_id", ""))):
            lines.append(
                f"- {item.get('rule_id')} [{item.get('signal')} / {item.get('source')}]："
                f"{item.get('status', 'observation')} / 样本 {item.get('sample_count', 0)}"
                f"（有效 {item.get('valid_count', 0)} / 弃权 {item.get('abstain_count', 0)}"
                f" / 无效 {item.get('invalid_count', 0)}）/ A {item.get('A', 0):.4f}"
                f" / F {item.get('F', 0):.4f} / R {item.get('R', 0):.4f}"
                f" / 收缩A {item.get('shrunk_a', 0):.4f}"
            )
    else:
        lines.append("- 暂无规则切片样本")
    lines.append("")

    if metrics_path:
        acceptance = summarize_acceptance(metrics_path, stats_path, gaps_path)
        lines += [
            "## 运行验收（最近 3 次）",
            "",
            f"- 状态：{'ok' if acceptance['ok'] else '未达标'}",
            f"- 候选 / 接受：{acceptance['candidates']} / {acceptance['accepted']}",
            f"- 打标签：{acceptance['labeled']}；晋升草稿：{acceptance['promotion_drafts']}；"
            f"晋升 ok/failed：{acceptance['promotions_ok']} / {acceptance['promotions_failed']}",
            f"- 统计非空：{'是' if acceptance['stats_non_empty'] else '否'}"
            f"（signals {acceptance['signals']}）",
            f"- 错误码：{acceptance['error_counts']}",
            f"- 缺口：{acceptance['gap_counts']}",
            "",
        ]

    current = "未发布"
    frozen = False
    if bundle_root:
        pointer = bundle_root / "current"
        if pointer.exists() or pointer.is_symlink():
            current = pointer.resolve().name
        frozen = (bundle_root / "frozen.json").exists()
    lines += [
        "## 版本状态",
        "",
        f"- 当前版本：{current}",
        f"- 晋升冻结：{'是' if frozen else '否'}",
        "",
    ]
    return "\n".join(lines)
