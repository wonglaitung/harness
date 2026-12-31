"""AI 趋势本体与经验聚合测试。"""

from __future__ import annotations

import json
from datetime import date

import pytest
import yaml
from harness_scraper.experience.ai_trends import (
    analyze_ai_trends,
    build_ai_asset_prompt,
    load_ai_ontology,
    render_ai_trend_overview,
    render_ai_trend_report,
    write_ai_trend_report,
)

ONTOLOGY = {
    "version": 1,
    "name": "测试趋势本体",
    "experience": {"window_days": 4, "previous_window_days": 4, "half_life_days": 14},
    "trends": [
        {
            "id": "agent_runtime",
            "name": "运行时",
            "description": "运行时与沙箱",
            "keywords": ["agent runtime", "沙箱"],
        },
        {
            "id": "security_governance",
            "name": "治理",
            "description": "安全治理",
            "keywords": ["security", "治理"],
        },
    ],
}


def _write_ontology(path, payload=None):
    path.write_text(
        yaml.safe_dump(payload or ONTOLOGY, sort_keys=False, allow_unicode=True),
        encoding="utf-8",
    )
    return path


def _write_report(root, day: str, slug: str, title: str, body: str, judgment: str = "✅"):
    path = root / day / "ai" / f"{slug}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        f"# {title}\n\n| 维度 | 评分 | 证据 |\n|---|---|---|\n"
        f"| **总体判断** | {judgment} | 测试 |\n\n{body}\n",
        encoding="utf-8",
    )
    return path


def test_ai_trends_load_validate_and_aggregate(tmp_path):
    ontology = _write_ontology(tmp_path / "ai_trends.yaml")
    reports = tmp_path / "output"
    _write_report(reports, "2026-01-01", "alpha-1", "Agent Runtime 1", "agent runtime 沙箱")
    _write_report(
        reports, "2026-01-02", "alpha-2", "Agent Runtime 2", "agent runtime 安全", "⚠️"
    )
    _write_report(reports, "2026-01-02", "sec-1", "安全治理", "security 治理")
    loaded = load_ai_ontology(ontology)
    assert [item["id"] for item in loaded["trends"]] == [
        "agent_runtime",
        "security_governance",
    ]

    report = analyze_ai_trends(ontology, reports, date(2026, 1, 3))
    assert report["counts"]["current_reports"] == 3
    assert report["counts"]["new_paradigm_current"] == 2
    by_id = {item["id"]: item for item in report["trends"]}
    assert by_id["agent_runtime"]["current_reports"] == 2
    assert by_id["agent_runtime"]["new_paradigm"] == 1
    assert by_id["security_governance"]["current_reports"] == 1
    assert by_id["agent_runtime"]["current_weight"] > 0
    rendered = render_ai_trend_report(report)
    assert "AI 趋势经验总结" in rendered
    assert "运行时" in rendered
    assert "agent_runtime" not in rendered
    assert "2026-01-02" in rendered

    markdown_path = tmp_path / "AI_TRENDS.md"
    stats_path = tmp_path / "ai_trend_stats.json"
    write_ai_trend_report(report, markdown_path, stats_path)
    assert "运行时" in markdown_path.read_text(encoding="utf-8")
    assert "agent_runtime" not in markdown_path.read_text(encoding="utf-8")
    assert json.loads(stats_path.read_text(encoding="utf-8"))["counts"]["current_reports"] == 3


def test_ai_trend_asset_prompt_includes_ontology_and_trends(tmp_path):
    ontology = _write_ontology(tmp_path / "ai_trends.yaml")
    reports = tmp_path / "output"
    _write_report(reports, "2026-01-02", "alpha", "Agent Runtime", "agent runtime")
    prompt, digest = build_ai_asset_prompt(ontology, reports, date(2026, 1, 3))
    assert "运行时" in prompt
    assert "agent_runtime" not in prompt
    assert "趋势归属" in prompt
    assert "当前趋势" in prompt
    assert len(digest["projection"]) == 64
    assert len(digest["ontology"]) == 64


def test_ai_trends_ontology_rejects_duplicate_and_missing_keywords(tmp_path):
    payload = dict(ONTOLOGY)
    payload["trends"] = [ONTOLOGY["trends"][0], ONTOLOGY["trends"][0]]
    duplicate = _write_ontology(tmp_path / "dup.yaml", payload)
    with pytest.raises(ValueError, match="ai_ontology_invalid_trend_id"):
        load_ai_ontology(duplicate)

    payload = {
        **ONTOLOGY,
        "trends": [{"id": "x", "name": "X", "keywords": []}],
    }
    missing = _write_ontology(tmp_path / "missing.yaml", payload)
    with pytest.raises(ValueError, match="ai_ontology_invalid_keywords"):
        load_ai_ontology(missing)


def test_email_abbreviation_glossary_is_conditional():
    from harness_scraper.glossary import annotate_abbreviations

    content = (
        "# 标题\n\nHN 讨论 MCP，同时观察 HSI 与 10Y 美债和 bp 变化；"
        "个股信号 sector_resonance 与 AI 趋势 eval_verification。"
    )
    annotated = annotate_abbreviations(content)
    assert "## 术语说明" in annotated
    assert "**HN**：Hacker News（海外技术社区）" in annotated
    assert "**MCP**：Model Context Protocol（模型上下文协议）" in annotated
    assert "**HSI**：恒生指数" in annotated
    assert "**10Y**：10年期美债收益率" in annotated
    assert "**bp**：基点（1bp=0.01%）" in annotated
    assert "港股信号「板块全线共振」" not in annotated  # 已本地化正文，不再解释 ID
    assert "板块全线共振" in annotated
    assert "评测、验证与证据" in annotated
    assert "sector_resonance" not in annotated
    assert "eval_verification" not in annotated
    assert "**GPU**" not in annotated
    plain = "# 只有中文的标题\n\n没有缩写。"
    assert annotate_abbreviations(plain) == plain


def test_ai_trend_overview_is_chinese_and_compact(tmp_path):
    ontology = _write_ontology(tmp_path / "ai_trends.yaml")
    reports = tmp_path / "output"
    _write_report(reports, "2026-01-02", "alpha", "Agent Runtime", "agent runtime 沙箱")
    report = analyze_ai_trends(ontology, reports, date(2026, 1, 3))
    overview = render_ai_trend_overview(report)
    assert "## AI 趋势概览" in overview
    assert "运行时" in overview
    assert "agent_runtime" not in overview
    assert "rising" not in overview
    assert "本期代表报告" in overview


def test_email_composition_order_and_no_ids():
    import importlib.util
    from pathlib import Path

    script_path = Path(__file__).resolve().parents[1] / "scripts" / "send_intelligence_email.py"
    spec = importlib.util.spec_from_file_location(
        "send_intelligence_email", str(script_path)
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    overview = "## AI 趋势概览\n\n- 运行时：1 篇"
    reports = "# 报告\n\nHN 讨论 sector_resonance"
    ai_mail = module.compose_ai_email(overview, reports)
    assert ai_mail.index("AI 趋势概览") < ai_mail.index("## 术语说明") < ai_mail.index("# 报告")
    assert "sector_resonance" not in ai_mail
    assert "板块全线共振" in ai_mail

    stock_mail = module.compose_stock_email("# 报告\n\nEval 与 sector_resonance")
    assert stock_mail.startswith("# 报告")
    assert stock_mail.index("# 报告") < stock_mail.index("## 术语说明")
    assert "sector_resonance" not in stock_mail
    assert "板块全线共振" in stock_mail
