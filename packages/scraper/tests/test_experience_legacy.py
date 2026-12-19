"""历史报告导入测试：先验自动合并、严格样本与账本隔离。"""

from __future__ import annotations

import json
from datetime import date

from harness_scraper.cli import DEFAULT_GATE_CONFIG, DEFAULT_ONTOLOGY, DEFAULT_RULES
from harness_scraper.experience import import_legacy, load_ledger
from harness_scraper.experience import legacy as legacy_module

REPORT = """# 测试 00700.HK 回购

## 事件概要
- **事件**：腾讯控股大额回购 1.5亿港元
- **时间**：2026-04-05 10:00
- **信号类型**：**看多**
- **可执行性**：**可执行**
- **来源等级**：**A**（港交所）

## 宏观否决层
- **方向判定**：**暂停/观望**
- **仓位上限**：**30%**

## 信号优先级
| 确定性 | ☆☆☆☆☆/5 | 官方公告 |
| 时效性 | ☆☆☆/5 | 当日 |
| 赚钱概率 | ☆☆☆☆/5 | 历史胜率 75% |
"""


def test_import_legacy_is_strict_and_isolated(tmp_path, monkeypatch):
    days = ("2026-04-01", "2026-04-02", "2026-04-03", "2026-04-05", "2026-04-07")
    for index, day in enumerate(days):
        reports_dir = tmp_path / "output" / day / "stocks"
        reports_dir.mkdir(parents=True)
        content = (
            REPORT.replace("**可执行性**：**可执行**", "**可执行性**：**待验证**")
            if index == 0
            else REPORT
        )
        (reports_dir / "buyback.md").write_text(content, encoding="utf-8")

    ontology = tmp_path / "ontology.yaml"
    ontology.write_text(DEFAULT_ONTOLOGY.read_text(encoding="utf-8"), encoding="utf-8")
    rules = tmp_path / "rules.yaml"
    rules.write_text(DEFAULT_RULES.read_text(encoding="utf-8"), encoding="utf-8")
    monkeypatch.setattr(
        legacy_module, "fetch_prices", lambda *args: (100.0, 112.0, 1000.0, 1050.0)
    )

    priors_path = tmp_path / "legacy_priors.json"
    ledger_path = tmp_path / "legacy_ledger.jsonl"
    report = import_legacy(
        reports_dir=tmp_path / "output",
        config_path=DEFAULT_GATE_CONFIG,
        ontology_path=ontology,
        rules_path=rules,
        ledger_path=ledger_path,
        priors_path=priors_path,
        today=date(2026, 7, 15),
    )
    assert report.reports == 5
    assert report.strict_candidates == 5
    assert report.imported == 5
    assert report.merged_aliases >= 1
    priors = json.loads(priors_path.read_text(encoding="utf-8"))
    assert priors["by_signal"]["buyback_wave"] == 5
    records = load_ledger(ledger_path)
    assert len(records) == 5
    assert records[0].source == "legacy_report"
    assert records[0].signal == "buyback_wave"
    assert records[0].hit is True
    assert "buyback" in ontology.read_text(encoding="utf-8")
