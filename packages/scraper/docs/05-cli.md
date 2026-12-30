# 05 - CLI 使用指南

## 概述

Scraper CLI 提供两种执行模式：

| 命令 | 模式 | 说明 |
|------|------|------|
| `goal` | 目标驱动（推荐） | Agent 自主运行直到目标达成 |
| `agent` | 单次执行 | 一次性运行，适合简单任务 |

**默认行为**：`harness-scraper` 等同于 `harness-scraper goal`

## 基本命令

### 运行情报抽取

```bash
# AI 情报抽取（默认，目标驱动）
harness-scraper

# 等同于
harness-scraper goal

# 指定技能
harness-scraper --skill hk-stocks-alpha

# 详细输出
harness-scraper -v
harness-scraper --verbose

# 自定义目标
harness-scraper goal "提取 5 个 Rust 生态项目"

# 单次执行模式（旧方式）
harness-scraper agent "只关注前端框架类项目"
```

### 配置管理

```bash
# 创建默认配置文件
harness-scraper config

# 查看当前配置
harness-scraper config --show
```

### 技能管理

```bash
# 列出可用技能
harness-scraper skills
```

## 命令详解

### goal 命令（推荐）

目标驱动执行，Agent 自主运行直到目标达成。

```bash
harness-scraper goal [OPTIONS] [GOAL]
```

**选项**：

| 选项 | 说明 | 默认值 |
|------|------|--------|
| `--skill` | 技能名称（全局选项，需放在子命令前） | `ai-intelligence` |
| `--max-iterations` | 最大迭代次数 | `20` |
| `--timeout` | 超时时间（秒） | `1800` |
| `-v, --verbose` | 详细输出（全局选项，需放在子命令前） | `False` |
| `GOAL` | 目标描述 | 技能默认目标 |

> 注意：`--skill` 和 `-v/--verbose` 是**全局选项**，必须放在子命令（如 `goal`、`agent`）之前。例如 `harness-scraper --skill hk-stocks-alpha goal`、`harness-scraper -v agent`。

**示例**：

```bash
# 默认运行（AI 情报）
harness-scraper goal

# 港股信号（全局 --skill 放在子命令前）
harness-scraper --skill hk-stocks-alpha goal

# 自定义目标
harness-scraper goal "提取 5 个 MCP 相关项目"

# 限制迭代次数
harness-scraper goal "提取 AI 情报" --max-iterations 15

# 设置超时
harness-scraper goal "深度分析" --timeout 600
```

**输出示例**：

```
🎯 Goal: 提取 AI 行业情报：识别 3 个以上新范式项目

21:03:14 [INFO] Loaded skill: ai-intelligence
21:03:15 [INFO] Fetching RSS feeds...
21:03:20 [INFO] Fetching Hacker News...
21:03:30 [INFO] Saved: output/2026-07-04/project1.md

=== Goal Result ===
Status: GoalStatus.ACHIEVED
Iterations: 4
✅ Goal achieved!
```

### agent 命令

运行情报抽取 Agent。

```bash
harness-scraper agent [OPTIONS] [PROMPT]
```

**选项**：

| 选项 | 说明 | 默认值 |
|------|------|--------|
| `--skill` | 技能名称（全局选项，需放在子命令前） | `ai-intelligence` |
| `-v, --verbose` | 详细输出（全局选项，需放在子命令前） | `False` |
| `PROMPT` | 自定义提示词 | 默认提示词 |

**示例**：

```bash
# 默认运行
harness-scraper agent

# 港股分析（全局 --skill 放在子命令前）
harness-scraper --skill hk-stocks-alpha agent

# 自定义提示词
harness-scraper agent "这次关注 Rust 生态的新项目"

# 详细模式（全局 -v 放在子命令前）
harness-scraper -v agent
```

### config 命令

管理配置文件。

```bash
harness-scraper config [OPTIONS]
```

**选项**：

| 选项 | 说明 |
|------|------|
| `--show` | 显示当前配置 |

**示例**：

```bash
# 创建配置文件
harness-scraper config
# 输出: Created config file: ~/.harness/scraper.yaml

# 查看配置
harness-scraper config --show
# 输出:
# LLM: openai @ https://api.openai.com/v1
# Model: gpt-4o-mini
# Output: packages/scraper/output
```

### skills 命令

列出可用技能。

```bash
harness-scraper skills
```

**输出**：

```
Available skills in packages/scraper/skills:

  --skill ai-intelligence
  --skill hk-stocks-alpha

Usage:
  harness-scraper --skill hk-stocks-alpha
```

### gate-event 命令（P0 试点）

对结构化事件 JSON 做确定性三维校验（格式/事实/逻辑），通过后返回 0，拒绝返回 1。

```bash
harness-scraper gate-event output/2026-06-13/stocks/event.json \
  --snapshots experience/snapshots \
  --run-id replay-1 \
  --json
```

- `--snapshots` / `--ontology` / `--rules` 可覆盖冻结资产路径；默认取仓库内 `experience/snapshots`、`ontology/experience.yaml`、`rules/experience_rules.yaml`。
- 每次校验追加一行结构化日志到 `experience/events.jsonl`，只记 `run_id`、`event_id`、判定与错误码，不记正文；`--no-log` 可关闭。
- 证据必须由 `snapshot_id` + `locator`（字符区间）逐字定位，并由确定性 parser 解析后与 `facts` 字段比对；哈希不符、引文错位、数值不符、来源降级、宏观否决命中、仓位越限均会拒绝。

### compute-labels 命令（P0.5 冻结口径）

按 `eval/gate.yaml` 从价格样例计算可复算标签，用于人工复算与代码结果对账。

```bash
harness-scraper compute-labels cases.json --config eval/gate.yaml
```

输入为单个价格样例 JSON 或其数组；`decision_validity` 与 `forecast_hit` / `adverse_move` 分开输出，无效样本按配置保守归零计分。

### ledger-apply / experience-report 命令（P1 试点）

```bash
harness-scraper ledger-apply cases.json --ledger experience/ledger.jsonl
harness-scraper experience-report --ledger experience/ledger.jsonl --consistency 0.9
```

`ledger-apply` 以 `event_id` 幂等写入标签账本；`experience-report` 输出 `valid/abstain/invalid`、`C/E`、`|D|` 与 `A/F/R` 分子分母，最终审计集只出现在 `audit.event_ids` / `audit.metrics`，不参与指标计算。`--baseline` 与 `--consistency` 同时给出时，附带配对 bootstrap 的 `delta_ci`；跨模型一致率 `S` 目前由外部评测提供，P2 才接入自动跑模型。

### promote 命令（P2 试点）

```bash
harness-scraper promote job.json --apply
```

`job.json` 给出候选资产目录、审查结论、缺口事件、负例、快照目录、基线与恢复样本。命令校验别名冲突、独立审查、缺口是否闭合、负例是否仍被拒、`ΔQ` bootstrap 下界与硬门槛；通过才以 `assets/ontology/v/<版本>/` 整体写入并原子切换 `current` 符号链接。审计集退化会写 `frozen.json` 冻结后续晋升；`rollback(root, version)` 可切回旧版本。

### propose / review 命令（LLM 接线）

```bash
harness-scraper propose <gap-id> --gaps experience/gaps.jsonl --out candidate/
harness-scraper review <patch-id> <gap-id> --patch-dir candidate/ --out review.json
```

模型标识优先取运行环境：`HARNESS_LLM_MODEL` 指定提案模型、`HARNESS_LLM_REVIEWER_MODEL` 指定审查模型，未设置时才回退 `eval/gate.yaml` 的 `review.proposer_model` / `review.reviewer_model`。默认走 OpenAI 兼容端点（`HARNESS_LLM_BASE_URL` / `HARNESS_LLM_API_KEY` 与既有会话头）；`HARNESS_LLM_PROVIDER=anthropic` 走 Anthropic 兼容端点。provider 前缀会被剥离，实际发往网关的是模型名本身。GitHub Actions 的新步要求 URL 与 Key 来自 Secrets：`LLM_GO_BASE_URL`、`LLM_GO_API_KEY`，模型名来自 `LLM_MODEL` 与新增的 `LLM_REVIEWER_MODEL`；审查者身份由环境强制注入，模型自称不予采信。

### import-legacy 命令（一次性初始经验）

```bash
harness-scraper import-legacy --no-merge        # 先看先验候选与严格样本数
harness-scraper import-legacy                   # 自动合并达标别名/信号，并写入 legacy 账本
```

从 `output/*/stocks/*.md` 的历史报告挖先验（信号/别名/来源等级/误报模式）写入 `experience/legacy_priors.json`，并自动把达到 5 份报告支撑的别名/信号合并进本体（别名冲突跳过）。严格样本要求「来源等级 A + 单一港股代码 + 事件日期 + 完整价格」，报告自己写的可执行性不作为筛选条件（结论仍由真实价格重算），标签写入**独立**的 `experience/legacy_ledger.jsonl`，`source=legacy_report`，不参与晋升回归或 golden。`--no-merge` 只生成候选不改资产。

### extract / label-pending 命令（每日闭环）

```bash
harness-scraper extract                     # 抓快讯 → 原文快照 → LLM 事件 JSON → gate
harness-scraper extract --raw news.txt      # 用已有原文，跳过抓取
harness-scraper label-pending               # 为已满 10 个交易日的事件回填价格标签
```

`extract` 用 `opencode-go/hy4-flash` 产出事件 JSON，quote 由代码在原文中定位（金额支持 `亿/万/港元/HKD/千分位/M/B/K`，日期支持 `- / .` 与中文年月日；原文仅月-日时用 `date_month_day_v1` 按事件年份补全，gate 用事件 `event_date` 年份复算；不合法记录 `quote_not_parseable:<field>`），只有过 gate 的事件写入 `output/<日期>/stocks/`，失败进缺口池；`subject.type` 只接受白名单类型且 `subject.code` 必须非空；stock 代码规范化为 5 位（`2513.HK` → `02513`），非数字或超长拒绝；无法识别时按 `event_schema_invalid:subject_type_invalid|subject_code_missing:<type>|subject_code_invalid:stock` 拒绝并计入运行指标，不静默归类；可识别 11 类信号（原技能 7 类 + 从历史报告提炼的政策/监管、IPO/制度红利、业绩/财报、减持/配售）。`--date` 可指定日期，`--max-events` 默认 5。`label-pending` 按 `gate.yaml` 的基准用 yfinance 拉 T+1 开盘 / T+10 复权收盘，以 `event_id` 幂等写入账本；随后自动刷新 `experience/stats.json` 经验统计，为「有新标签且仍有开放缺口」的事件生成 `experience/promotions/<日期>/<event>/job.json` 草稿。运行时本体/规则/gate 统一从 `assets/ontology/current` 读取；`S` 在 `--auto-promote` 且存在待裁决 job 时自动跑 `consistency-run`（无候选不调模型），否则读取 `experience/consistency.json`，缺失按 0.0 fail-closed；CLI 默认不自动晋升；每日 Action 以 `--auto-promote` 运行，只对通过独立审查、负例/夹具与 ΔQ 硬门槛的候选自动切换版本；成功把原缺口标 `resolved`（记录 `resolved_version`），失败累计 `attempts/last_error`，2 次后标 `rejected`，并写一条 `status=rejected` 的 `promotion_error` 观测记录。正常策略型 gate 拒绝直接以 `status=rejected` 入池，不长期占用 open。`--today` 可指定日期便于回放；`refresh-experience` 可只刷新统计。`.github/workflows/daily-intelligence.yml` 在抓取 job 后独立运行飞轮 job：`report-ingest` / `extract` → `label-pending --auto-promote` → `dashboard`；只有存在待裁决 job 时 `label-pending` 才自动调用三模型生成 S。每日 Action 会重试仍 open 的既有晋升 job，最多 2 次。

### eval-fixtures 命令（Phase 2 夹具评测）

```bash
harness-scraper eval-fixtures
harness-scraper eval-fixtures --write-baseline
```

读取 `eval/fixtures.jsonl`（47 条：36 条 golden 正例 + 4 条最终审计正例 + 7 条负例），在临时目录生成冻结快照并逐条跑 gate；全部与 `expected_pass/expected_errors` 一致返回 0。`--write-baseline` 写 `eval/baseline.json`（含 fixtures digest、计数与逐例结果），重复运行输出一致。夹具同时供晋升的 fixture 模式使用；审计期夹具只用于晋升后的审计健康度判定。

### replay / rollback 命令（Phase 3）

```bash
harness-scraper replay --manifest experience/manifest.json
harness-scraper rollback 1 --bundle-root packages/scraper/assets/ontology
```

`report-ingest` 只接受来自工具快照的逐字 quote（不采信报告正文转述；优先选包含全部 quote 的快照），并兼容工具快照的 `tool/session_id` 元数据；工具抓取阻塞请求使用 daemon 线程与超时（`fetch_hkex` 单源 30s、`fetch_financial_news` 60/30s），避免超时线程阻塞进程退出；`extract` / `report-ingest` 生成的事件在 `provenance` 冻结 `asset_version / rule_id / effective_date_required`；`label-pending` 把 `DecisionContext` 复制进账本（不复算旧版本），`stats.json` / dashboard 展示规则切片 `observing` 统计。评测审计集由显式 `audit_event_ids` + `audit_ratio` 事件哈希永久分桶，验证窗按最新非审计日期滚动。`extract` / `report-ingest` 每次运行写 `experience/manifest.json`（代码 commit、模型、prompt/skill 摘要、工具版本、快照 sha256、gate/本体/规则摘要与事件列表）。`replay` 只用冻结快照与资产重放 gate，不重跑 LLM，检测事件是否漂移；`rollback` 把 `current` 指回指定版本目录（版本不存在返回非 0）。

### acceptance 命令（Phase 4 验收）

```bash
harness-scraper acceptance
harness-scraper dashboard --out experience/DASHBOARD.md
```

读取 `experience/run_metrics.jsonl`、`experience/stats.json`、`experience/gaps.jsonl`，汇总最近 3 次 `extract / report-ingest / label-pending` 的候选/接受数、打标签、晋升 ok/failed、错误码趋势、统计是否非空与缺口分类；全部达标返回 0。看板同步展示「运行验收（最近 3 次）」小节。

### capture-gaps / flywheel 命令

```bash
harness-scraper capture-gaps event.json --gaps experience/gaps.jsonl
harness-scraper flywheel job.json --apply
```

`capture-gaps` 把 gate 的 `unknown_signal` / `unmapped` 自动写成缺口池记录（别名缺口需要事件 `provenance.suggested_signal` 给出目标信号）。`flywheel` 用一份 job JSON 串起「提案 → 独立审查 → 晋升裁决 → 版本原子切换」，任一步失败都不晋升。

### consistency / consistency-run 命令（S 自动计算）

```bash
harness-scraper consistency outputs.json --out consistency.json
harness-scraper consistency-run          # 按 gate.yaml 冻结夹具 ID 跑三模型
harness-scraper experience-report --ledger experience/ledger.jsonl \
  --consistency-file consistency.json
harness-scraper label-pending             # 默认读取 experience/consistency.json 的 S
```

`outputs.json` 是 `{model, fixture_id, event}` 数组；`eval/gate.yaml` 的 `metrics.consistency_models` 锁定固定模型集，只有三个模型都在且固定字段（含 `abstain_reason`、`links`、`conflicts`）完全一致、理由非空且 ≥20 字的样本才计为一致。`consistency-run` 按 `metrics.consistency_fixture_ids` 冻结的非审计正例 ID 调三模型并经同一抽取归一化后写 `experience/consistency_outputs.json` 与 `experience/consistency.json`；`label-pending --auto-promote` 仅在有候选 job 且未给显式 S 时自动运行 `consistency-run` 并落盘；无候选时读取既有 `experience/consistency.json`（可用 `--consistency-file` / `--consistency` 显式覆盖），缺失按 0.0 fail-closed。

### ai-trends 命令（AI 趋势经验）

```bash
harness-scraper ai-trends --today 2026-12-29
```

读取 `output/*/ai/*.md` 与 `ontology/ai_trends.yaml`，按当前/上一窗口聚合趋势经验，写 `experience/AI_TRENDS.md` 与 `experience/ai_trend_stats.json`；`run_goal.py --skill ai-intelligence` 自动把本体与趋势摘要注入生成 prompt，AI 报告需写 `## 趋势归属`。详见 `08-ai-trends.md`。

### dashboard 命令（只读看板）

```bash
harness-scraper dashboard --out experience/DASHBOARD.md
```

从账本、一致性报告、gate 日志、缺口池与版本指针汇总 Markdown 看板：晋升指标（审计集已排除）、审计集单独报告、一致性明细、gate 判定/错误码、缺口分类与当前版本/冻结状态。看板只读不裁决，重复运行输出一致。

## 输出说明

### 运行输出

```
21:03:14 [INFO] harness_scraper.agent: Loaded skill: ai-intelligence
21:03:14 [INFO] harness_scraper.agent: Running IntelAgent with prompt: ...
21:03:15 [INFO] harness_scraper.tools.fetch_rss: Fetched 10 articles from ...
21:03:20 [INFO] harness_scraper.tools.fetch_hn: Fetched 15 posts with score >= 150
21:03:25 [INFO] harness_scraper.tools.save_one_pager: Saved: packages/scraper/output/2026-06-13/project.md

=== Agent Result ===
[Agent 输出内容]
```

### 生成文件

```
packages/scraper/output/
├── 2026-06-13/
│   ├── project1.md
│   ├── project2.md
│   └── ...
├── 2026-06-14/
│   └── ...
└── MEMORY.md
```

## 环境变量

Scraper 支持通过环境变量覆盖配置：

```bash
# LLM 配置
export HARNESS_LLM_PROVIDER=openai
export HARNESS_LLM_BASE_URL=https://api.openai.com/v1
export HARNESS_LLM_API_KEY=sk-xxx
export HARNESS_LLM_MODEL=gpt-4o-mini
export HARNESS_LLM_TEMPERATURE=0.1
export HARNESS_LLM_MAX_TOKENS=8192

# 运行
harness-scraper
```

## 配置文件

### 配置文件位置

```
~/.harness/scraper.yaml
```

### 配置文件示例

```yaml
# Harness Scraper Configuration

# LLM Configuration
llm:
  provider: "openai"
  base_url: "https://api.openai.com/v1"
  api_key: ""  # Or set via HARNESS_LLM_API_KEY env var
  model: "gpt-4o-mini"
  temperature: 0.1
  max_tokens: 8192

  # Alternative: DeepSeek
  # provider: "openai"
  # base_url: "https://api.deepseek.com/v1"
  # api_key: "sk-xxx"
  # model: "deepseek-chat"

  # Alternative: Local vLLM
  # provider: "openai"
  # base_url: "http://localhost:8000/v1"
  # model: "Qwen2.5-7B-Instruct"

# Data Sources (for reference, skill may override)
sources:
  rss:
    - url: "https://openai.com/blog/rss.xml"
      name: "OpenAI Blog"
    - url: "https://huggingface.co/blog/feed.xml"
      name: "Hugging Face Blog"

  hacker_news:
    min_points: 150

  github_trending:
    languages: ["python", "typescript"]
    since: "daily"

# Output
output:
  directory: "packages/scraper/output"
```

## 使用场景

### 日常 AI 情报追踪

```bash
# 每天运行一次
harness-scraper

# 查看生成的 One-Pagers
ls packages/scraper/output/$(date +%Y-%m-%d)/
```

### 股票市场监控

```bash
# 运行股票分析
harness-scraper --skill hk-stocks-alpha

# 查看分析结果
cat packages/scraper/output/$(date +%Y-%m-%d)/*.md
```

### 自定义领域

```bash
# 创建自定义技能（注意：当前仅从 packages/scraper/skills/ 加载，
# 用户目录 ~/.harness/skills/ 的覆盖尚未实现，请放在仓库技能目录）
cat > packages/scraper/skills/crypto-analysis.md << 'EOF'
# Crypto Intelligence

Extract crypto/blockchain intelligence.

## Judgment Criteria
...
EOF

# 运行
harness-scraper --skill crypto-analysis
```

## 常见问题

### Q: 为什么没有生成 One-Pager？

**可能原因**：

1. **没有找到高价值内容**：Agent 根据技能判断标准过滤了所有内容
2. **LLM 配置错误**：检查 API Key、Base URL
3. **网络问题**：检查是否能访问数据源

**解决方法**：

```bash
# 使用 verbose 模式查看详细日志
harness-scraper -v
```

### Q: 如何添加新的 RSS 源？

**方法 1：修改配置文件**

```yaml
sources:
  rss:
    - url: "https://new-rss-source.com/feed.xml"
      name: "New Source"
```

**方法 2：使用自定义提示词**

```bash
harness-scraper agent "使用 fetch_rss 抓取 https://new-source.com/feed.xml"
```

### Q: 如何使用本地模型？

```yaml
llm:
  provider: "openai"
  base_url: "http://localhost:8000/v1"  # vLLM 或 Ollama
  model: "Qwen2.5-7B-Instruct"
  api_key: ""  # 本地模型不需要
```

### Q: 如何避免重复抓取？

1. **MEMORY.md**：Agent 自动参考记忆文件
2. **技能中的已知实体列表**：在技能中列出成熟项目

```markdown
## Known Mature Projects

vLLM, LangChain, Ollama, ...
```

## 进阶用法

### Python API

```python
import asyncio
from harness_scraper import IntelAgent
from harness_scraper.config import load_config

async def main():
    # 加载配置
    config = load_config()

    # 创建 Agent
    agent = IntelAgent(
        config,
        skill="ai-intelligence",
        memory_path="packages/scraper/output/MEMORY.md",
    )

    # 运行
    result = await agent.run("提取 AI 情报", verbose=True)
    print(result.content)

asyncio.run(main())
```

### 定时运行

#### 方式 1：GitHub Actions CI（推荐）

项目内置 GitHub Actions 工作流，自动每日运行并发送邮件：

```yaml
# .github/workflows/daily-intelligence.yml
on:
  schedule:
    - cron: '0 22 * * *'  # 每天 06:00 HKT
  workflow_dispatch:       # 手动触发
```

**配置 GitHub Secrets**：

| Secret | 说明 |
|--------|------|
| `EMAIL_SENDER` | 发件邮箱 |
| `EMAIL_PASSWORD` | 邮箱密码/授权码 |
| `SMTP_SERVER` | SMTP 服务器 (如 `smtp.163.com`) |
| `RECIPIENT_EMAIL` | 收件邮箱 |
| `LLM_API_KEY` | LLM API Key |
| `LLM_BASE_URL` | LLM API URL |
| `LLM_MODEL` | 模型名称 |

**手动触发**：

1. 进入 GitHub Actions 页面
2. 选择 "每日情报推送" workflow
3. 点击 "Run workflow"
4. 可选择运行特定技能或全部

#### 方式 2：本地 cron

```bash
# 使用 cron 定时运行
crontab -e

# 每天早上 9 点运行
0 9 * * * cd /path/to/harness/packages/scraper && uv run python scripts/run_scraper.py --skill ai-intelligence
0 9 * * * cd /path/to/harness/packages/scraper && uv run python scripts/run_scraper.py --skill hk-stocks-alpha
```

#### 方式 3：手动运行脚本

```bash
# 运行 AI 情报抽取
cd packages/scraper
uv run python scripts/run_scraper.py --skill ai-intelligence --timeout 180

# 运行港股监控
uv run python scripts/run_scraper.py --skill hk-stocks-alpha

# 发送邮件（可选）
uv run python scripts/send_intelligence_email.py           # 发送
uv run python scripts/send_intelligence_email.py --dry-run # 预览
```

### 输出目录结构

```
packages/scraper/output/
├── 2026-06-13/
│   ├── ai/              # AI 情报 (domain="ai")
│   │   ├── mcp.md
│   │   └── autoresearch.md
│   └── stocks/          # 股票分析 (domain="stocks")
│       ├── 00700.md
│       └── macro.md
├── 2026-06-14/
│   └── ...
└── MEMORY.md            # 已处理项目记录
```

### 邮件通知

CI 工作流会发送两封邮件：

1. **AI 情报日报** - 包含 `ai/` 目录下的 One-Pagers
2. **港股异动日报** - 包含 `stocks/` 目录下的 One-Pagers

邮件使用 HTML 格式，支持 Markdown 渲染（表格、列表、链接）；发送前由 `harness_scraper.glossary` 根据正文实际出现的英文缩写与本体英文 ID 自动在顶部附加「术语说明」（HN/MCP/LLM/RAG/MoE/HSI/HSTECH/IPO/ETF/10Y/bp 等，以及 `sector_resonance`、`eval_verification` 等本体 ID 的中文名称），AI 与港股两封邮件共用同一份术语表；技能规范也要求正文优先写中文名、首次出现用「中文名（缩写/ID）」。

## 下一步

- [01-overview.md](./01-overview.md) - 了解 Scraper 整体架构
- [04-skills.md](./04-skills.md) - 了解技能系统
- [06-configuration.md](./06-configuration.md) - 了解配置说明