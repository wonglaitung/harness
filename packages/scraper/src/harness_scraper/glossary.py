"""邮件/报告共用的英文缩写术语说明。"""

from __future__ import annotations

import re
from pathlib import Path

import yaml

_TERMS: tuple[tuple[str, str, str], ...] = (
    (r"\bAI\b", "AI", "人工智能"),
    (r"\bHN\b", "HN", "Hacker News（海外技术社区）"),
    (r"\bMCP\b", "MCP", "Model Context Protocol（模型上下文协议）"),
    (r"\bRAG\b", "RAG", "Retrieval-Augmented Generation（检索增强生成）"),
    (r"\bLLM\b", "LLM", "Large Language Model（大语言模型）"),
    (r"\bMoE\b", "MoE", "Mixture of Experts（混合专家）"),
    (r"\bKV\b", "KV", "Key-Value（键值缓存）"),
    (r"\bGPU\b", "GPU", "Graphics Processing Unit（图形处理器）"),
    (r"\bCPU\b", "CPU", "中央处理器"),
    (r"\bAPI\b", "API", "Application Programming Interface（应用程序接口）"),
    (r"\bSDK\b", "SDK", "Software Development Kit（软件开发工具包）"),
    (r"\bCLI\b", "CLI", "Command Line Interface（命令行工具）"),
    (r"\bIDE\b", "IDE", "Integrated Development Environment（集成开发环境）"),
    (r"\bREADME\b", "README", "项目说明文档"),
    (r"\bRSS\b", "RSS", "Really Simple Syndication（信息订阅源）"),
    (r"\bRL\b", "RL", "Reinforcement Learning（强化学习）"),
    (r"\bA2A\b", "A2A", "Agent-to-Agent（智能体间协议）"),
    (r"\bHSI\b", "HSI", "恒生指数"),
    (r"\bHSTECH\b", "HSTECH", "恒生科技指数"),
    (r"\bIPO\b", "IPO", "Initial Public Offering（首次公开募股）"),
    (r"\bETF\b", "ETF", "Exchange Traded Fund（交易型开放式指数基金）"),
    (r"\bAH\b", "AH", "A股与H股"),
    (r"\bPE\b", "PE", "市盈率"),
    (r"\bPB\b", "PB", "市净率"),
    (r"\bROE\b", "ROE", "净资产收益率"),
    (r"\bEPS\b", "EPS", "每股收益"),
    (r"\bbp\b", "bp", "基点（1bp=0.01%）"),
    (r"\bpct\b", "pct", "百分点/百分比"),
    (r"\b10Y\b", "10Y", "10年期美债收益率"),
    (r"\b2Y\b", "2Y", "2年期美债收益率"),
    (r"\bT\+1\b", "T+1", "事件后第1个交易日"),
    (r"\bT\+10\b", "T+10", "事件后第10个交易日"),
    (r"\bAgent\b", "Agent", "智能体"),
    (r"\bHarness\b", "Harness", "Agent 运行/治理框架"),
    (r"\bBenchmark\b", "Benchmark", "基准测试"),
    (r"\bEval\b", "Eval", "评测"),
    (r"\bRepo\b", "Repo", "代码仓库"),
)


def _ontology_labels() -> list[tuple[str, str]]:
    """读取本体英文 ID → 中文展示名，供邮件与报告本地化。"""
    result: list[tuple[str, str]] = []
    root = Path(__file__).parents[2]
    stock_asset = root / "assets" / "ontology" / "current" / "ontology.yaml"
    if stock_asset.is_file():
        try:
            data = yaml.safe_load(stock_asset.read_text(encoding="utf-8")) or {}
            for signal, spec in sorted((data.get("signals") or {}).items()):
                aliases = spec.get("aliases") or []
                label = str(spec.get("label") or (aliases[0] if aliases else signal))
                result.append((signal, label))
        except (OSError, yaml.YAMLError):
            pass
    ai_asset = root / "ontology" / "ai_trends.yaml"
    if ai_asset.is_file():
        try:
            data = yaml.safe_load(ai_asset.read_text(encoding="utf-8")) or {}
            for trend in data.get("trends") or []:
                if isinstance(trend, dict) and trend.get("id"):
                    result.append(
                        (str(trend["id"]), str(trend.get("name") or trend["id"]))
                    )
        except (OSError, yaml.YAMLError):
            pass
    return result


def localize_ontology_ids(content: str) -> str:
    """把正文中的本体英文 ID 替换为中文展示名（含可选反引号包裹）。"""
    for identifier, label in _ontology_labels():
        pattern = rf"`?{re.escape(identifier)}`?"
        content = re.sub(pattern, label, content)
    return content


def abbreviation_section(content: str) -> str:
    """返回实际出现的英文缩写说明块；无缩写返回空串。"""
    content = localize_ontology_ids(content)
    found: list[tuple[str, str]] = []
    seen: set[str] = set()
    for pattern, label, explanation in _TERMS:
        if label in seen:
            continue
        if re.search(pattern, content):
            found.append((label, explanation))
            seen.add(label)
    if not found:
        return ""
    lines = ["## 术语说明", ""]
    lines.extend(f"- **{label}**：{explanation}" for label, explanation in found)
    return "\n".join(lines)


def annotate_abbreviations(content: str) -> str:
    """本地化本体 ID，并在正文后附加实际出现的英文缩写说明。"""
    content = localize_ontology_ids(content)
    section = abbreviation_section(content)
    if not section:
        return content
    return content + "\n\n---\n\n" + section
