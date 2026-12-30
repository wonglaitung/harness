# AI 趋势本体与经验总结

> 与股票流程同构，但不复用价格标签：AI 领域当前用「本体归类 + 时间窗经验」做可观测趋势总结，不伪造 T+10 收益结果。

## 资产与入口

| 项 | 位置 | 说明 |
|---|---|---|
| 趋势本体 | `ontology/ai_trends.yaml` | 11 个趋势节点、关键词、窗口/半衰期配置、版本与 digest |
| 聚合实现 | `src/harness_scraper/experience/ai_trends.py` | 读取 `output/*/ai/*.md`，解析标题、总体判断、状态与证据 |
| 当前报告 | `experience/AI_TRENDS.md` | 当前 trend 经验总结（Markdown） |
| 统计产物 | `experience/ai_trend_stats.json` | 同口径结构化指标与代表报告 |
| CLI | `harness-scraper ai-trends` | 重新生成报告与统计 |
| 生成注入 | `run_goal.py`（`ai-intelligence`） | 自动把本体 + 当前趋势摘要注入 prompt |

## 经验口径

- **当前窗口**：默认最近 14 天；**上一窗口**：前 14 天。
- **归类**：标题/正文命中本体关键词；英文按词边界匹配，中文按子串匹配；一篇报告可命中多个趋势。
- **单报告权重**：`0.5 ** (age_days / half_life_days) × status_weight`，`new_paradigm=1.0`、`observing=0.5`、`unjudged=0.6`、`rejected=0.2`。
- **趋势状态**：按当前/上期报告占比变化判断，`> +0.03 rising`、`< -0.03 cooling`，否则 `steady`；首次出现 `emerging`，无样本 `inactive`。
- **排序**：当前窗口加权经验降序，其次报告数。

## 报告与生成约束

- `AI_TRENDS.md` 列出趋势排行、升温/降温结论、趋势明细与代表报告路径，展示层只用中文趋势名。
- AI 邮件开头先插入「AI 趋势概览（近 14 天）」（升温/平稳降温/代表报告，全中文），顺序为「趋势概览 → 术语说明 → 报告正文」；股票邮件保持报告正文在前、术语说明在后。
- AI 报告模板要求末尾输出 `## 趋势归属`（中文趋势名 + 理由，不写英文 ID）；`run_goal.py` 会把本体中文节点与当前排行注入生成 prompt；邮件发送前也会把历史报告中的本体英文 ID 自动替换为中文名。
- 趋势经验只是观测/提示，不替代事件 gate 或自动改写 ontology；后续若要升级为可晋升经验，需要定义 AI 领域的结果标签与审计集，不能直接套用股票 `ΔQ`。

## 重新生成

```bash
harness-scraper ai-trends --today 2026-12-29
```

默认读取 `output/`，写入 `experience/AI_TRENDS.md` 与 `experience/ai_trend_stats.json`；CI 的 `experience-flywheel` job 每日自动刷新。
