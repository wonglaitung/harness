"""AI 趋势经验：把 AI 报告按本体趋势节点聚合成可观测的 trend 经验。"""

from __future__ import annotations

import hashlib
import json
import os
import re
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import yaml

_DATE_IN_PATH = re.compile(r"(?<!\d)(\d{4}-\d{2}-\d{2})(?!\d)")
_TITLE = re.compile(r"^#\s+(.+)$", re.MULTILINE)
_JUDGMENT_ROW = re.compile(r"\|\s*\*\*总体判断\*\*\s*\|\s*([^|]+)\|")


def _read_yaml(path: Path) -> dict[str, Any]:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("ai_ontology_invalid")
    return data


def load_ai_ontology(path: Path) -> dict[str, Any]:
    """加载并校验 AI 趋势本体。"""
    data = _read_yaml(path)
    trends = data.get("trends")
    if not isinstance(trends, list) or not trends:
        raise ValueError("ai_ontology_missing_trends")
    seen: set[str] = set()
    normalized: list[dict[str, Any]] = []
    for item in trends:
        if not isinstance(item, dict):
            raise ValueError("ai_ontology_invalid_trend")
        trend_id = item.get("id")
        name = item.get("name")
        keywords = item.get("keywords")
        if not isinstance(trend_id, str) or not trend_id or trend_id in seen:
            raise ValueError("ai_ontology_invalid_trend_id")
        seen.add(trend_id)
        if not isinstance(name, str) or not name:
            raise ValueError(f"ai_ontology_invalid_name: {trend_id}")
        if (
            not isinstance(keywords, list)
            or not keywords
            or not all(isinstance(word, str) and word.strip() for word in keywords)
        ):
            raise ValueError(f"ai_ontology_invalid_keywords: {trend_id}")
        normalized.append(
            {
                "id": trend_id,
                "name": name,
                "description": str(item.get("description", "")),
                "keywords": [word.strip().lower() for word in keywords],
            }
        )
    experience = data.get("experience") or {}
    return {
        "version": int(data.get("version", 0)),
        "name": str(data.get("name", "AI 趋势本体")),
        "experience": {
            "window_days": int(experience.get("window_days", 14)),
            "previous_window_days": int(experience.get("previous_window_days", 14)),
            "half_life_days": float(experience.get("half_life_days", 14)),
        },
        "trends": normalized,
        "digest": hashlib.sha256(path.read_bytes()).hexdigest(),
    }


@dataclass(frozen=True)
class AIReport:
    path: Path
    date: date
    title: str
    status: str
    text: str


def _report_date(path: Path) -> date | None:
    for part in reversed(path.parts[:-1]):
        if len(part) == 10 and _DATE_IN_PATH.fullmatch(part):
            try:
                return date.fromisoformat(part)
            except ValueError:
                pass
    match = _DATE_IN_PATH.search(path.stem)
    if match:
        try:
            return date.fromisoformat(match.group(0))
        except ValueError:
            return None
    return None


def _judgment_status(text: str) -> str:
    match = _JUDGMENT_ROW.search(text)
    if not match:
        return "unjudged"
    value = match.group(1)
    if "✅" in value:
        return "new_paradigm"
    if "⚠️" in value or "⚠" in value:
        return "observing"
    if "❌" in value:
        return "rejected"
    return "unjudged"


def _display_path(path: Path, reports_dir: Path) -> str:
    try:
        return str(path.relative_to(reports_dir))
    except ValueError:
        return str(path)


def _load_reports(reports_dir: Path, as_of: date) -> list[AIReport]:
    result: list[AIReport] = []
    for path in sorted(reports_dir.glob("*/ai/*.md")):
        report_date = _report_date(path)
        if report_date is None or report_date > as_of:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        title_match = _TITLE.search(text)
        title = title_match.group(1).strip() if title_match else path.stem
        result.append(
            AIReport(
                path=path,
                date=report_date,
                title=title,
                status=_judgment_status(text),
                text=text,
            )
        )
    return result


def _keyword_hit(keyword: str, haystack: str, title: str) -> bool:
    if keyword.isascii():
        pattern = rf"(?<![a-z0-9]){re.escape(keyword)}(?![a-z0-9])"
        return bool(re.search(pattern, haystack) or re.search(pattern, title))
    return keyword in haystack or keyword in title


def _match_trends(report: AIReport, ontology: dict[str, Any]) -> list[str]:
    haystack = report.text.lower()
    title_lower = report.title.lower()
    matched: list[str] = []
    for trend in ontology["trends"]:
        if any(_keyword_hit(word, haystack, title_lower) for word in trend["keywords"]):
            matched.append(trend["id"])
    return matched


def _weight(report: AIReport, as_of: date, half_life_days: float) -> float:
    age = max((as_of - report.date).days, 0)
    recency = 0.5 ** (age / half_life_days) if half_life_days > 0 else 1.0
    status_weight = {
        "new_paradigm": 1.0,
        "observing": 0.5,
        "rejected": 0.2,
        "unjudged": 0.6,
    }.get(report.status, 0.6)
    return recency * status_weight


def _state(current: int, previous: int, total_current: int, total_previous: int) -> str:
    if current == 0:
        return "inactive"
    if previous == 0:
        return "emerging"
    current_share = current / max(total_current, 1)
    previous_share = previous / max(total_previous, 1)
    delta = current_share - previous_share
    if delta > 0.03:
        return "rising"
    if delta < -0.03:
        return "cooling"
    return "steady"


def analyze_ai_trends(
    ontology_path: Path,
    reports_dir: Path,
    as_of: date,
    window_days: int | None = None,
    previous_days: int | None = None,
) -> dict[str, Any]:
    """按本体聚合窗口内 AI 报告，输出趋势经验与证据。"""
    ontology = load_ai_ontology(ontology_path)
    settings = ontology["experience"]
    current_days = window_days or settings["window_days"]
    prior_days = previous_days or settings["previous_window_days"]
    half_life = settings["half_life_days"]
    current_start = as_of - timedelta(days=current_days - 1)
    previous_end = current_start - timedelta(days=1)
    previous_start = previous_end - timedelta(days=prior_days - 1)
    reports = _load_reports(reports_dir, as_of)

    current_reports = [item for item in reports if current_start <= item.date <= as_of]
    previous_reports = [
        item for item in reports if previous_start <= item.date <= previous_end
    ]
    matched_current = {item.path: _match_trends(item, ontology) for item in current_reports}
    matched_previous = {
        item.path: _match_trends(item, ontology) for item in previous_reports
    }
    rows: list[dict[str, Any]] = []
    for trend in ontology["trends"]:
        trend_id = trend["id"]
        cur = [
            item for item in current_reports if trend_id in matched_current[item.path]
        ]
        prev = [
            item for item in previous_reports if trend_id in matched_previous[item.path]
        ]
        cur_weight = sum(_weight(item, as_of, half_life) for item in cur)
        prev_weight: Any = None
        if prev:
            prev_weight = sum(
                _weight(item, previous_end, half_life) for item in prev
            )
        total_current = max(len(current_reports), 1)
        total_previous = max(len(previous_reports), 1)
        cur_share = len(cur) / total_current
        prev_share = len(prev) / total_previous
        top = sorted(
            cur,
            key=lambda item: (-_weight(item, as_of, half_life), -item.date.toordinal()),
        )[:3]
        rows.append(
            {
                "id": trend_id,
                "name": trend["name"],
                "description": trend["description"],
                "current_reports": len(cur),
                "previous_reports": len(prev),
                "delta": len(cur) - len(prev),
                "share_current": round(cur_share, 4),
                "share_previous": round(prev_share, 4),
                "share_delta": round(cur_share - prev_share, 4),
                "current_weight": round(cur_weight, 4),
                "previous_weight": round(prev_weight, 4) if prev_weight is not None else None,
                "new_paradigm": sum(1 for item in cur if item.status == "new_paradigm"),
                "state": _state(len(cur), len(prev), total_current, total_previous),
                "top_reports": [
                    {
                        "date": item.date.isoformat(),
                        "title": item.title,
                        "status": item.status,
                        "path": _display_path(item.path, reports_dir),
                    }
                    for item in top
                ],
            }
        )
    rows.sort(key=lambda row: (-row["current_weight"], -row["current_reports"], row["id"]))
    top_reports = sorted(
        current_reports,
        key=lambda item: (-_weight(item, as_of, half_life), item.title),
    )[:5]
    return {
        "ontology": {
            "name": ontology["name"],
            "version": ontology["version"],
            "digest": ontology["digest"],
        },
        "as_of": as_of.isoformat(),
        "window": {
            "current_days": current_days,
            "previous_days": prior_days,
            "half_life_days": half_life,
        },
        "counts": {
            "current_reports": len(current_reports),
            "previous_reports": len(previous_reports),
            "new_paradigm_current": sum(
                1 for item in current_reports if item.status == "new_paradigm"
            ),
            "new_paradigm_previous": sum(
                1 for item in previous_reports if item.status == "new_paradigm"
            ),
        },
        "trends": rows,
        "top_reports": [
            {
                "date": item.date.isoformat(),
                "title": item.title,
                "status": item.status,
                "path": _display_path(item.path, reports_dir),
            }
            for item in top_reports
        ],
    }


_STATE_LABELS = {
    "rising": "升温",
    "steady": "平稳",
    "cooling": "降温",
    "emerging": "新兴",
    "inactive": "无样本",
}
_STATUS_LABELS = {
    "new_paradigm": "新范式",
    "observing": "观察中",
    "rejected": "否",
    "unjudged": "未判定",
}


def state_label(state: str) -> str:
    return _STATE_LABELS.get(state, state)


def render_ai_trend_report(report: dict[str, Any]) -> str:
    """把趋势经验渲染成确定性 Markdown。"""
    counts = report["counts"]
    lines = [
        f"# AI 趋势经验总结（{report['as_of']}）",
        "",
        f"- 本体：{report['ontology']['name']} v{report['ontology']['version']}",
        f"- 当前窗口：{report['window']['current_days']} 天（{counts['current_reports']} 篇报告，"
        f"新范式 {counts['new_paradigm_current']} 篇）",
        f"- 上一窗口：{report['window']['previous_days']} 天（{counts['previous_reports']} 篇报告，"
        f"新范式 {counts['new_paradigm_previous']} 篇）",
        "- 口径：按本体关键词归类，按时效半衰期与新范式状态加权；仅经验观测，不替代 gate 裁决。",
        "",
        "## 趋势排行",
        "",
        "| # | 趋势 | 状态 | 当前/上期 | 加权经验 | 新范式 | 代表报告 |",
        "|---|---|---|---|---|---|---|",
    ]
    for index, row in enumerate(report["trends"], start=1):
        top = row["top_reports"][0] if row["top_reports"] else None
        evidence = f"{top['date']} {top['title']}" if top else "—"
        lines.append(
            f"| {index} | {row['name']} | {state_label(row['state'])} | "
            f"{row['current_reports']} / {row['previous_reports']} "
            f"({row['share_delta']:+.2f}) | "
            f"{row['current_weight']:.4f} | {row['new_paradigm']} | {evidence} |"
        )
    lines += ["", "## 当前趋势结论", ""]
    rising = [
        row
        for row in report["trends"]
        if row["state"] in {"rising", "emerging"} and row["current_reports"] > 0
    ]
    cooling = [row for row in report["trends"] if row["state"] == "cooling"]
    if rising:
        lines.append("- 升温/新兴：")
        for row in rising[:5]:
            lines.append(
                f"  - {row['name']}：{row['current_reports']} 篇，"
                f"较上期 {row['delta']:+d}，占比变化 {row['share_delta']:+.2f}，"
                f"加权 {row['current_weight']:.2f}"
            )
    else:
        lines.append("- 升温/新兴：暂无")
    if cooling:
        lines.append("- 降温：")
        for row in cooling[:5]:
            lines.append(
                f"  - {row['name']}：{row['current_reports']} 篇，"
                f"较上期 {row['delta']:+d}，占比变化 {row['share_delta']:+.2f}"
            )
    lines += ["", "## 趋势明细", ""]
    for row in report["trends"]:
        if not row["current_reports"]:
            continue
        lines.append(
            f"### {row['name']}\n"
            f"- 描述：{row['description']}\n"
            f"- 状态：{state_label(row['state'])}；"
            f"当前 {row['current_reports']} / 上期 {row['previous_reports']}；"
            f"新范式 {row['new_paradigm']}；加权经验 {row['current_weight']:.2f}"
        )
        for item in row["top_reports"]:
            lines.append(f"- 证据：{item['date']} [{item['title']}]({item['path']})")
        lines.append("")
    lines += ["## 本期高权重报告", ""]
    for item in report["top_reports"]:
        lines.append(
            f"- {item['date']} [{item['title']}]({item['path']})"
            f"（{_STATUS_LABELS.get(item['status'], item['status'])}）"
        )
    return "\n".join(lines) + "\n"


def render_ai_trend_overview(report: dict[str, Any]) -> str:
    """给每日 AI 邮件开头的简短趋势概览（全中文展示）。"""
    if report["counts"]["current_reports"] == 0:
        return ""
    as_of = date.fromisoformat(report["as_of"])
    start = as_of - timedelta(days=report["window"]["current_days"] - 1)
    lines = [
        f"## AI 趋势概览（近 {report['window']['current_days']} 天）",
        "",
        f"> 经验窗口：{start.isoformat()} ~ {report['as_of']}｜"
        f"本期报告 {report['counts']['current_reports']} 篇｜"
        f"新范式 {report['counts']['new_paradigm_current']} 篇｜"
        f"上期报告 {report['counts']['previous_reports']} 篇",
        "",
    ]
    rising = [
        row
        for row in report["trends"]
        if row["state"] in {"rising", "emerging"} and row["current_reports"] > 0
    ][:3]
    others = [
        row
        for row in report["trends"]
        if row["current_reports"] > 0 and row not in rising
    ][:3]
    if rising:
        lines += ["### 升温趋势"]
        for row in rising:
            lines.append(
                f"- {row['name']}：{row['current_reports']} 篇"
                f"（上期 {row['previous_reports']}，占比 {row['share_delta']:+.2f}，"
                f"新范式 {row['new_paradigm']}）"
            )
        lines.append("")
    if others:
        lines += ["### 平稳 / 降温趋势"]
        for row in others:
            lines.append(
                f"- {row['name']}：{row['current_reports']} 篇"
                f"（上期 {row['previous_reports']}，占比 {row['share_delta']:+.2f}）"
            )
        lines.append("")
    if report["top_reports"]:
        lines += ["### 本期代表报告"]
        for item in report["top_reports"][:3]:
            status = _STATUS_LABELS.get(item["status"], item["status"])
            lines.append(f"- {item['date']} {item['title']}（{status}）")
        lines += ["", "> 单篇报告末尾「趋势归属」说明与上述趋势的关系；完整明细见 AI_TRENDS.md。"]
    return "\n".join(lines)


def _public_report(report: dict[str, Any]) -> dict[str, Any]:
    """面向展示的统计不输出 ontology 英文 ID，只保留中文名。"""
    public = dict(report)
    public["trends"] = [
        {
            **{key: value for key, value in row.items() if key != "id"},
            "state": state_label(str(row["state"])),
        }
        for row in report["trends"]
    ]
    public["top_reports"] = [
        {**item, "status": _STATUS_LABELS.get(item["status"], item["status"])}
        for item in report["top_reports"]
    ]
    return public


def write_ai_trend_report(
    report: dict[str, Any], markdown_path: Path, stats_path: Path
) -> None:
    markdown_path.parent.mkdir(parents=True, exist_ok=True)
    stats_path.parent.mkdir(parents=True, exist_ok=True)
    for path, content in (
        (markdown_path, render_ai_trend_report(report)),
        (
            stats_path,
            json.dumps(_public_report(report), sort_keys=True, ensure_ascii=False) + "\n",
        ),
    ):
        temp = path.with_name(f".{path.name}.tmp")
        temp.write_text(content, encoding="utf-8")
        os.replace(temp, path)


def build_ai_asset_prompt(
    ontology_path: Path,
    reports_dir: Path,
    as_of: date,
    window_days: int | None = None,
) -> tuple[str, dict[str, str]]:
    """给 AI 生成任务注入趋势本体与当前经验摘要。"""
    report = analyze_ai_trends(ontology_path, reports_dir, as_of, window_days)
    rows = [row for row in report["trends"] if row["current_reports"]][:5]
    lines = [
        "## AI 趋势本体与当前经验（必须参考）",
        "趋势节点：",
    ]
    ontology = load_ai_ontology(ontology_path)
    for trend in ontology["trends"]:
        lines.append(
            f"- {trend['name']}（关键词：{', '.join(trend['keywords'])}）"
        )
    lines += [
        f"当前趋势（截止 {report['as_of']}，当前窗口 {report['window']['current_days']} 天）：",
    ]
    for row in rows:
        lines.append(
            f"- {row['name']}：{state_label(row['state'])}，"
            f"当前/上期 {row['current_reports']}/"
            f"{row['previous_reports']}，加权 {row['current_weight']:.2f}，"
            f"新范式 {row['new_paradigm']}"
        )
    lines += [
        "报告要求：将本期事件归入上述中文趋势名（可多个），在报告末尾写 "
        "`## 趋势归属`，列出 `中文趋势名：理由`；正文与归属中不得输出 "
        "ontology 英文 ID 或内部 ID；结论必须结合当前 trend 经验，"
        "不得编造未在证据中出现的采用量/社区热度。",
    ]
    projection = "\n".join(lines)
    digest = {
        "ontology": ontology["digest"],
        "projection": hashlib.sha256(projection.encode("utf-8")).hexdigest(),
        "trend_sample": hashlib.sha256(
            json.dumps(report, sort_keys=True, ensure_ascii=False).encode("utf-8")
        ).hexdigest(),
    }
    return projection, digest
