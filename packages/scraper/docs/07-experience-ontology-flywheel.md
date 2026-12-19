# 股票分析经验本体与自动质量飞轮（设计稿 v2）

> 状态：v2.1，P0 / P0.5 / P1 / P2 已实现并通过本地验证；本文既是设计基线，也是当前落地状态的说明。
> **结论先行**：先冻结 §4.5 标签口径、§5.1 字段级证据、§7 指标与 §8 版本发布，再让自动化跑「缺口 → 提案 → 独立审查 → 代码裁决 → 晋升」。自动化的是这条流水线，不承诺系统自己学会；关键决策仍由确定性 gate 把关。

## 0. 已对齐的决策（v2 修订）

| 议题 | 结论 |
|---|---|
| 目标产物 | 结构化事件抽取；one-pager 降级为事件 JSON 的下游渲染模板 |
| 本体内容 | 市场分析的**已验证经验**（信号→条件→传导→失效→结果），不是实体字典 |
| 优化目标 | **短期方向预测的可校准性**（命中率 + 超额收益，逆行率作风险护栏）；不优化「当时判断是否合规」，也不自动判定传导叙事对错 |
| 判断权 | 部分代码化：来源/证据/数值/仓位由代码裁决；方向判断由 LLM 给出但必须落到字段；价格只更新经验假设的权重 |
| 换模型一致性 | 事件 JSON 关键字段与 gate 结果一致即可；`rationale` 文字可不同 |
| 评测集 | LLM 起草，但必须有原文快照、字段级证据映射，并由**独立于提案模型的审查模型**复核；最终审计集不参与晋升 |
| 晋升方式 | gate 通过即版本+1 自动合入，以**整体版本目录 + 原子切换**发布；显式重建 baseline 并留 diff |
| 冷启动 | 从 `hk-stocks-alpha` 技能抽种子本体与规则 |
| 主指标 | 组合指标，且覆盖率/弃权率/样本构成/置信区间为硬约束；详见 §7 |
| 样本门槛 | 自动晋升统一要求 ≥30 个 `valid` 方向样本，`invalid` 不计入该门槛；低频信号只标观察，不自动晋升 |
| 首个样板 | 港股通资金流入 |

## 0.1 当前落地状态

| 阶段 | 提交 | 已落地内容 |
|---|---|---|
| P0 | `c4391cbd` | 事件 JSON 契约、快照元数据、种子本体/规则 YAML、三维 gate、结构化 gate 日志、`temperature` 透传 |
| P0.5 | `134acfb5` | `eval/gate.yaml` 冻结口径、标签计算、滚动前向切分、最终审计集隔离、`compute-labels` |
| P1 | `aba723e4` | 幂等经验账本、`A/F/R` 与计数报告、配对 bootstrap CI、`ledger-apply` / `experience-report` |
| P2 | `f934a432` | 缺口池、别名自动提案、独立审查、晋升门禁、整体版本目录原子切换与回退 |
| LLM 接线 | `042eb1e0` | `propose` / `review` 用冻结模型调用 OpenAI 兼容端点；审查者身份由配置强制注入；兼容 Python 3.10 |
| 闭环 | `a5fceba3`、`1dd97759` | `capture-gaps` 自动沉淀缺口、`flywheel` 一键串联、跨模型结构化一致率 `S` 自动计算 |
| 历史报告导入 | 本轮 | `import-legacy`：先验自动合并进本体；严格样本（A级来源+单一代码+日期+完整价格，不看报告自称可执行性）用真实价格重算标签，写入独立 legacy 账本 |
| 每日闭环 | 本轮 | `extract`（新闻→事件 JSON→gate，拒绝自动入缺口池）与 `label-pending`（T+10 价格→账本→经验统计→晋升任务草稿→自动 `flywheel --apply`），cron 两条命令即可运行 |

**验证基线**：`pytest packages/scraper/tests -q` 53/53 通过；ruff 通过；mypy 仅剩仓库原有的 `yaml` stub 缺失（`config.py` 同样存在），非本次引入。

**残余风险与边界**：
- 实时流式看板未做；已提供只读静态看板 `dashboard`，从账本/一致性/gate 日志/缺口池汇总 Markdown，重复运行输出一致，但不参与裁决。
- 真实联通：在 OpenCode Go 网关用本地 Go key 验证 `opencode-go/hy4-flash`（提案）、`opencode-go/deepseek-v4.1-flash`（审查）、`opencode-go/hy4`、`opencode-go/deepseek-v4-pro` 均可用；`deepseek-flash` 不在 Go 模型集，返回 400，因此冻结配置保留 `deepseek-v4.1-flash`。单测仍用假客户端，不依赖外网。
- `S` 仍需三个模型先产出事件 JSON 才能计算，CLI 只消费产物，不自动跑三模型。
- 审计集切分与阈值由配置冻结；审计集退化会写 `frozen.json` 冻结晋升，但尚未用真实长周期数据验证统计功效。
- 低频信号样本不足 30 时只标观察，不自动晋升；golden 仍由 LLM 起草，靠双锚与独立审查约束标签偏差。

## 0.2 信息流与数据流

### 决策信息流

```mermaid
flowchart TD
    A[每日 CI / HKT 06:00] --> B["extract"]
    B --> C["抓取快讯和公告<br/>fetch_financial_news / fetch_hkex"]
    C --> D["原文快照<br/>sha256 + char_count"]
    D --> E["LLM 提案<br/>HARNESS_LLM_MODEL"]
    E --> F["确定性归一化<br/>signal / 金额 / 来源 / 证据定位"]
    F --> G{"三维 gate<br/>格式 / 事实 / 逻辑"}
    G -- 通过 --> H["结构化事件 JSON<br/>output/日期/stocks"]
    G -- 拒绝 --> I["rejected/ + capture_gaps<br/>experience/gaps.jsonl"]
    H --> J["label-pending<br/>T+1 开盘 / T+10 复权收盘"]
    J --> K["标签账本<br/>experience/ledger.jsonl<br/>source=gate"]
    K --> L["经验统计<br/>experience/stats.json"]
    K --> M["晋升任务草稿<br/>promotions/日期/event/job.json"]
    M --> N["flywheel --apply<br/>提案 → 独立审查 → 代码 gate"]
    N -- 通过 --> O["版本目录 vN<br/>current 原子切换"]
    N -- 拒绝 --> P["留缺口池 / 记录原因"]
    I --> M
    L --> Q["dashboard<br/>DASHBOARD.md"]
    O --> Q
    A -.-> R["旧 run_goal.py<br/>仍生成 Markdown 报告"]
```

### 落盘数据流：入库资产 vs 运行时产物

```mermaid
flowchart LR
    subgraph C[入库资产与语料]
        ONT["ontology/experience.yaml<br/>11 信号 + 别名"]
        RULE["rules/experience_rules.yaml<br/>闸门 + 正负例"]
        CFG["eval/gate.yaml<br/>口径 / 权重 / 双模型"]
        MD["output/**/stocks/*.md<br/>431 份历史报告"]
    end
    subgraph R[运行时产物，不入库]
        SNAP["experience/snapshots"]
        EVT["output/日期/stocks/*.json"]
        REJ["rejected/*.json"]
        GAP["experience/gaps.jsonl"]
        LED["ledger.jsonl<br/>source=gate"]
        LLEG["legacy_ledger.jsonl<br/>source=legacy_report"]
        STAT["stats.json<br/>signal × source"]
        PRIORS["legacy_priors.json"]
        JOB["promotions/**/job.json"]
        BUNDLE["assets/ontology/vN<br/>current 指针"]
        DASH["DASHBOARD.md"]
    end
    MD --> PRIORS
    PRIORS --> ONT
    MD --> LLEG
    LLEG --> STAT
    SNAP --> EVT
    EVT --> REJ
    REJ --> GAP
    EVT --> LED
    LED --> STAT
    LED --> JOB
    GAP --> JOB
    JOB --> BUNDLE
    ONT --> BUNDLE
    RULE --> BUNDLE
    CFG --> JOB
    STAT --> DASH
    BUNDLE --> DASH
```

`gate` 与 `legacy_report` 两个账本物理隔离：legacy 只进 `stats.json` 与看板，不参与晋升回归或 golden。

### 一次每日循环时序（T+10 标签滞后）

```mermaid
sequenceDiagram
    participant CI as GitHub Actions
    participant EX as extract
    participant PM as 提案模型 hy4-flash
    participant G as gate
    participant LB as label-pending
    participant YF as yfinance
    participant FL as flywheel
    participant RM as 审查模型 deepseek-v4.1-flash
    participant VER as 版本目录

    CI->>EX: extract --date HKT
    EX->>PM: 原文快照 + 抽取提示词
    PM-->>EX: 事件 JSON 提案
    EX->>G: 格式/事实/逻辑校验
    G-->>EX: 通过或拒绝
    EX->>EX: 落事件 JSON 或缺口记录

    CI->>LB: label-pending（仅处理满 10 交易日的事件）
    LB->>YF: T+1 开盘 / T+10 复权收盘 + 基准
    YF-->>LB: 价格
    LB->>LB: 写 ledger、刷新 stats、生成 job.json
    LB->>FL: 自动 flywheel --apply
    FL->>PM: 生成 YAML 补丁
    FL->>RM: 独立审查
    RM-->>FL: approve / reject
    FL->>FL: 代码 gate（别名冲突 / 负例 / ΔQ 下界 / 硬门槛）
    FL->>VER: 通过则写入 vN 并切换 current
```

实线均为自动步骤；只有 legacy 先验候选清单与人工抽查是可选人工环节。

## 1. 背景与问题

1. 技能内容以散文形式写在 system prompt 里（`../src/harness_scraper/agent.py:141-145`），宏观否决层、可执行性闸门、质量分、前后一致性全靠模型遵守；没有可 diff、可回归、可回退的资产。
2. 模型可换（`HARNESS_LLM_MODEL`），但报告质量随模型漂移；配置里的 `temperature: 0.1` 未透传给 `AgentHarness`，实际走 SDK 默认 `1.0`。
3. 历史回检默认只查 7 天、上限 30 天，且只对文件名做关键词匹配（`../src/harness_scraper/tools/read_history_report.py:74,98`）；「前次判断被证伪」靠模型下次报告自觉标注。
4. 「已验证的经验」目前不可验证：信号优先级矩阵里的推荐度、赚钱概率是人工先验，没有样本区间、样本数、口径，也没有事后结果回写。
5. v1 稿件存在五项缺口：价格指标与判断正确性混淆、gate 可被「少做判断」利用、双锚不足以证明事实、留出集会被反复晋升用熟、冻结输入与整体版本发布未闭合。本文 §4.5 / §5.1 / §7 / §8 分别收口。

## 2. 目标 / 非目标

**目标**
- 把技能里的经验沉淀为版本化资产（本体 + 规则 + 经验包络 + 冻结评测集）。
- 每次分析自动产生缺口，自动提案补丁，由确定性 gate 裁决，通过后自动晋升。
- 换模型后只要事件 JSON 关键字段与 gate 结果一致即视为可用，报告措辞不作一致性要求。

**非目标**
- 不做实时交易、不做自动下单；只做研究与经验验证。
- 不做知识图谱 / Web UI / 通用财报解析；本体只覆盖港股事件分析经验。
- 不做旧格式兼容：事件 JSON 是新唯一契约，one-pager 只从它渲染，不双写、不留回退分支（编码规约 #11）。
- 不自动判定「传导叙事是否正确」：只能检查字段完整性，语义对错交审计集与人工复核。

## 3. 参考与改造（FinOnto → 本设计）

| FinOnto 机制 | 本设计 | 差异原因 |
|---|---|---|
| `ontology/credit_core.yaml` 财报科目本体 | 经验本体：信号/条件/传导/失效/结果 | 输入是高噪声新闻，不是结构化披露 |
| `rules/rules.yaml` 条件→动作 + 负例 | 规则从散文抽成 YAML，带正负例与经验包络 | 只代码化来源/证据/数值/仓位，不代码化方向判断 |
| 人工抄夹具、`check-source` | LLM 起草事件 JSON，代码做快照定位 + 字段级数值比对 | 新闻无人工抄录环节；评测集也由 LLM 起草，故需快照 + 独立审查模型 |
| 人拍板 `/change`、人工重建基线 | gate 通过即自动合入，整体版本目录切换 + baseline 重建 + diff | 用户选择自动合入；留痕与可回退替代人工签字 |
| `eval --write-baseline` / `verify.py` | 滚动前向评测 + 最终审计集 + bootstrap 置信区间 + 冻结快照 | 「准」由可复算标签定义，不是模型自评 |
| 模板 profile 下游消费 | one-pager 渲染器消费事件 JSON 的标准字段 | 文字差异隔离在 `rationale` / 传导逻辑字段 |

## 4. 核心资产：经验本体

### 4.1 节点类型

| 节点 | 内容 | 种子来源（skill 行号） |
|---|---|---|
| `Signal` | 回购潮、游戏版号、指数纳入/扩容、港股通流入、板块共振、投行评级、牛熊证重货区；另从 431 份历史股票报告提炼出政策/监管松绑（113）、IPO/制度红利（76）、业绩/财报（55）、减持/配售（21）四类，共 11 类；附带先验确定性/时效性/赚钱概率/推荐度 | `:105-118` + `output/*/stocks/*.md` 主题扫描 |
| `Condition` | 宏观三态（加息未结束/暂停观望/降息开启）、可执行性四字段、来源等级 A/B/C、禁止交易窗口 | `:77-101`、`:326-337` |
| `Transmission` | 基本面→估值、资金面→南向/外资、宏观配合（**仅结构完整性校验，不自动评分**） | `:354-359` |
| `Invalidator` | 判断作废条件、逆行阈值（10 个交易日、复权超额收益 ≤ −8%）、幂等避免「追认」 | `:234`、`:492` |
| `Outcome` | 标签与价格路径：`decision_validity` / `forecast_hit` / `adverse_move` / `excess` / invalid 原因 | 代码按 §4.5 计算，不来自 LLM |
| `Experience` | 样本区间/样本数/数据来源/计算口径/置信区间/时间衰减权重/冻结输入摘要 | 飞轮统计产出 |

### 4.2 关系（声明式，不硬编码在 Python）

```
Signal --requires--> Condition
Signal --transmits_via--> Transmission
Signal --invalidated_by--> Invalidator
Signal --observed_in--> Outcome
Experience --measures--> Signal | Rule
```

约束示例（进 gate，不进提示词）：宏观判定为「加息未结束/衰退预期」时，任何 `Signal` 不得产出左侧看多结论；只有 B/C 级来源时结论必须降级为「待验证」；`position_cap` 不得突破否决层给出的上限。

### 4.3 规则形态

```yaml
id: R-HKFLOW-003
version: 3
target: forecast_direction        # 只优化 §4.5 的可复算标签
when:
  signal: hk_stock_connect_inflow
  all: [source_grade: A, fields_complete: true, consecutive_days: ">=3"]
then:
  action: 看多
  position_cap_from: macro_veto
prompt:                            # 三层提示语（观察 → 误报原因 → 人工核查）
  observed: "..."
  false_positive: "..."
  check: "..."
examples:
  positive: [fixture-id-1]
  negative: [fixture-id-2]         # 缺生效日 / 来源降级 / 宏观否决命中时必须不触发
experience:
  sample_window: [2026-01-01, 2026-06-30]
  sample_count: 34
  source: "fetch_hkex + yfinance"
  metric_spec: "§4.5 / §7（评测版本锁定）"
  ci: [lower, upper]
  weight: 0.83                     # 时间衰减后的有效权重
```

新规则没有负例、没有 `experience` 四要素或别名冲突 → 编译期硬失败，不进评测。

### 4.4 种子抽取（冷启动）

从 `../skills/hk-stocks-alpha.md` 一次性抽出：信号优先级矩阵 → `Signal`；宏观否决层 + 可执行性闸门 + 来源等级 + 禁止交易窗口 → `Condition`；传导逻辑 → `Transmission`；证伪与失效 → `Invalidator`。种子只定义 schema 和判定边界，**不填胜率**——`Experience` 首版全部标 `unverified`，等飞轮统计后再晋升。

### 4.5 标签与可复算口径（解决「价格 ≠ 判断正确性」）

**两个独立标签，禁止混用：**

- `decision_validity(T)`：在决策时点是否合规——gate 通过 + 必填字段齐备 + 宏观/来源/仓位约束满足。**纯确定性，不需要价格**。它回答「当时是否按规则做」，不回答「后来是否赚钱」。
- `forecast_hit(T+H)`：在固定口径下，方向预测是否在有效期命中。**只更新经验假设的权重**，不回头改 `decision_validity`。
- 传导叙事是否正确**不进入自动指标**，只检查字段存在性；语义对错由最终审计集与人工复核处理。

**固定口径（写入 `eval/gate.yaml`，按评测版本冻结）：**

| 项 | 定义 |
|---|---|
| 决策时点 `T` | 事件 `as_of` 所在交易日；产出发生在 T 收盘后 |
| 入场价 | T+1 开盘价；T+1 停牌则顺延至下一个可交易开盘，记录顺延原因 |
| 出场价 | T+H 收盘价，`H=10` 个交易日 |
| 复权 | 用 yfinance 复权收盘/开盘（拆股+分红）；复权因子缺失 → `invalid`，按 §7.1 统一分母计入失败侧 |
| 基准 | 默认 `^HSI`；港股通/科技类按 `gate.yaml` 的 `benchmark_by_signal` 取 `^HSTECH`；同窗口计算 |
| 超额收益 | `excess = (exit/entry − 1) − (bench_exit/bench_entry − 1)` |
| `forecast_hit` | 看多：`excess ≥ +2%`；看空：`excess ≤ −2%`；观望/待验证：`abstain`，不计入命中分母但计入弃权率 |
| `adverse_move` | 看多：`excess ≤ −8%`；看空：`excess ≥ +8%`；观望不计 |
| 有效期 | 仅 `T+1..T+H`；到期后价格不再改变标签 |
| 失效样本 | `invalid` 仅限：T+1 起整个 H 窗口无可交易价（停牌/退市）、复权因子缺失、基准或行情接口重试后仍缺失；T+1 单日停牌按入场价规则顺延，**不算 invalid**。所有 invalid 按 §7.1 进入统一方向分母并按失败计，进缺口池；不得静默丢弃 |

> 与技能里「价格反向 8%」的差异：此处统一改为**复权超额收益**口径，避免大盘波动与除权造成假信号；阈值可按评测版本配置，但一旦冻结不得在晋升过程中改动。

## 5. 数据契约：结构化事件 JSON

```jsonc
{
  "event_id": "hkflow|00700|2026-06-13|cls-12345",  // 业务唯一键，非随机
  "signal": "hk_stock_connect_inflow",
  "subject": {"type": "stock", "code": "00700"},
  "facts": {
    "event_date": "2026-06-13", "effective_date": null,
    "amount": 850000000, "unit": "HKD",
    "source_grade": "B", "source_url": "...", "as_of": "2026-06-13T16:00:00+08:00"
  },
  "evidence": [{
    "field": "amount", "snapshot_id": "snap-20260613-001",
    "locator": {"char_start": 1204, "char_end": 1231},
    "quote": "...", "parsed_value": 850000000, "parser": "amount_regex_v1"
  }],
  "judgment": {
    "direction": "看多 | 看空 | 观望 | 待验证", "position_cap": 0.3,
    "horizon": 10, "abstain_reason": null,
    "rationale": "至少 20 字，字段存在性与长度由 gate 检查"
  },
  "links": ["event-id-of-previous-day"],
  "unmapped": [], "findings": [], "conflicts": [],
  "provenance": {"model": "...", "prompt_hash": "...", "skill_version": "...", "run_id": "..."}
}
```

- `facts` / `evidence` / `links` / `conflicts` 是**事实层**，必须过 gate（快照定位、字段级解析比对、类型/范围、引用闭合）。
- `judgment.direction` / `position_cap` / `horizon` 是结构化判断字段，受 gate 约束但由 LLM 给出；`rationale` 是可差异文字层，必填且 ≥20 字，**空泛输出按失败处理**（见 §7.2）。
- `abstain` 必须给 `abstain_reason`；禁止用沉默跳过来规避打分。
- `outcome` 不进本 JSON，由账本按 `event_id` 关联写入（价格是确定性主源）。

### 5.1 快照与字段级证据（解决「引文存在 ≠ 证明字段」）

1. 每条 fixture 必须有冻结原文：`fixtures/<id>/snapshot.txt`（或 HTML）+ `snapshot.meta.json`（URL、抓取时间、SHA-256、编码、字符数）。
2. `evidence` 必须带 `locator`（字符区间或 DOM 路径）与 `snapshot_id`；gate 校验 `quote == snapshot[char_start:char_end]`，**逐字相等**，不接受近似匹配。
3. 数值/日期字段必须由 `parser`（确定性正则/日期解析器）从该 span 解析出 `parsed_value`，再与 `facts` 比对；**一条 quote 不得支撑多个无关字段**，未映射字段进 `unmapped`。
4. 多来源冲突：`conflicts` 列出各方值、来源等级、时间；按来源等级优先，同级冲突降级为「待验证」，不得静默择一。
5. 评测集即使由 LLM 起草，也必须满足 1–4，并由**独立于提案模型的审查模型**复核标签与映射；审查模型结论作为审计事件留痕，不参与提案（§6 步骤 5）。

## 6. 飞轮时序

```
新闻原文（冻结快照）→ LLM 提案事件 JSON → 代码 gate（格式/事实/逻辑三维）
  → parsed_events.json（可信）→ one-pager 渲染（下游）
  → 经验账本（当时 judgment + T+H 价格，按 §4.5 计算标签）
  → 滚动前向统计（组合指标 + bootstrap CI）
  → LLM 提案本体/规则补丁（缺口聚类 + 正负例）
  → 独立审查模型复核补丁（只读证伪）
  → gate（硬约束 + 留出窗口提升 + 双锚 + 冻结输入确定性复跑）
  → 整体版本目录原子切换（版本+1 + baseline 重建 + diff）→ 看板（只观测不裁决）
```

1. **缺口池**：`unmapped`、finding、快照/quote 错位、规则未命中/误触发、跨模型字段分歧、invalid 样本，自动入池并带 `run_id`。
2. **提案**：对缺口聚类后产出最小 YAML 补丁；单次补丁有体积上限；不改已有节点语义；别名冲突硬失败。
3. **裁决**：全部由代码完成，LLM 不参与裁决；详见 §7.4。
4. **晋升**：通过即发布新整体版本目录并切换 `current` 指针；缺口样本晋升为 fixture 前必须补齐快照与字段级映射；失败留在池中记录原因。
5. **评测集治理**：评测集 / 补丁由模型 A 起草，必须由**模型 B**（配置中固定、与 A 不同）复核；同一条样本不得既参与提案又参与其晋升判定。
6. **审计隔离**：最终审计集**永不参与晋升判定**，只出报告；滚动前向窗口按 §7.3 清除结果边界。

## 7. 指标、门槛与 gate

### 7.1 指标（全部由代码从冻结数据计算）

候选集按互斥三分，定义唯一、不得事后重分类：
- `valid`：方向为看多/看空且 §4.5 标签可计算。
- `abstain`：`观望/待验证`（必须带 `abstain_reason`），不进 `A/F/R` 分母，只进弃权率与计数报告。
- `invalid`：有方向但标签不可计算（复权因子缺失、整段停牌/退市、基准或行情缺失），**不丢弃**；与 `valid` 共同构成统一方向分母 `D = valid + invalid`。

统一计分（三指标共用 `D`，缺价格不得改善任何分数）：
- `hit`：valid 中看多 `excess ≥ +2%` / 看空 `excess ≤ −2%` 记 1；invalid 记 0。
- `adverse`：valid 中看多 `excess ≤ −8%` / 看空 `excess ≥ +8%` 记 1；invalid 记 1（不可评测按风险失败计，防止以缺价格压低逆行率）。
- `excess_for_score`：valid 取真实 `excess`（截断 ±20%）；invalid 取 `−2%`（命中阈值，防止以缺价格抬高收益）。

- `C` 有效覆盖率 = `valid` / 候选集事件总数（候选集来自冻结快照，不允许事后挑选）。弃权与无效不得计入分子，否则分类完整时恒等于 1，无法反映实际可评测比率。
- `E` 分类完整率 = `(valid + abstain + invalid)` / 候选集事件总数，**必须为 1**；它是完整性校验（`E < 1` 表示样本被静默丢弃），不是评分指标。
- `B` 弃权率 = `abstain` / `(valid + abstain + invalid)`。
- `M` 样本构成漂移 = 新样本在 `signal × source_grade` 上的分布与锁定基线的总变差距离。
- `A` 命中率 = `Σhit / |D|`。
- `F` 逆行/不可评测率 = `Σadverse / |D|`。
- `R` 超额收益均值 = `Σexcess_for_score / |D|`。
- `S` 结构化一致率 = 固定模型集 × 固定样本集 × 固定字段集上的完全一致比例（见 §7.2）。
- `Q = w1·A + w2·norm(R) + w3·S − w4·F`，初始权重 `0.25/0.25/0.3/0.2` 放配置；**`Q` 提升只是必要条件，不是充分条件**，还须过 §7.4 全部硬约束。

**每次晋升报告必须同时列出 `valid` / `abstain` / `invalid` 数量、`C` / `E`、`|D|`、以及 `A/F/R` 各自的分子与分母（三者分母均为 `|D|`）和 invalid 率 `invalid / |D|`。** invalid 率 > 0.10 直接阻断晋升（§7.4 第 4 条）；同一数据不得在不同指标中被静默排除、重分类或用不同分母解释。

### 7.2 一致性 `S` 的可复算定义

- 模型集：配置中固定的 3 个 `provider/model` 标识（不随 run 变化）。
- 样本集：冻结的固定 fixture ID 列表；输出缺失或格式非法计为不一致。
- 字段集：`signal`、`subject.code`、`facts.*`、`judgment.direction`、`judgment.position_cap`、`judgment.horizon`、`links`；`rationale` 不参与相等比较，但必须非空且 ≥20 字，否则整条样本计失败。
- 阈值：`S ≥ 0.85` 方可晋升；「一致但空泛」由 `rationale` 最小长度 + 字段必填 + 覆盖率硬约束共同拦截，不靠模型主观判断。

### 7.3 样本门槛与置信区间

- 自动晋升统一要求 **≥30 个 `valid` 方向样本**（不分信号频率；`abstain` 不计，`invalid` 仅按 §7.1 计入失败侧且受 ≤10% 上限约束）；低频信号（游戏版号、指数纳入）累计不足 30 时只标 `观察`，进入审计集报告与人工复核，**不自动晋升**。允许在 `gate.yaml` 声明显式 `pool_key` 合并同类事件，合并后仍需 ≥30。
- 置信区间：对候选版本与当前版本在滚动前向窗口上的配对差值做 **bootstrap 1000 次重采样（固定种子）**，取 95% 区间；晋升要求 `ΔQ` 的**下界 > 0** 且 `ΔF` 的上界 ≤ 0。
- 滚动前向：按若干 cutoff `c1..ck`，训练集为 `as_of < c` 的样本，验证集为 `[c, c+30天]`；因 `H=10` 交易日，验证集末尾 **10 个交易日内的样本清除**，不参与任何晋升判定，避免结果跨切分边界。
- 最终审计集：最近一段独立时间窗，**永不参与提案、训练、晋升**，只用于发布后报告；连续 3 次晋升后若审计集指标显著退化（bootstrap 下界 < 0），冻结自动晋升并转人工。

### 7.4 gate 的硬条件（全部确定性代码）

1. 格式维：schema、版本递增、别名唯一、正负例齐备、快照与 locator 齐备。
2. 事实维：`quote` 逐字命中快照 span；`parsed_value` 与 `facts` 一致；价格标签由 §4.5 代码计算；冲突已按来源等级处理。
3. 逻辑维：全量既有 fixture 回归不退化；负例仍不命中；仓位不突破否决层；引用闭合。
4. 防作弊维：`E = 1`（候选集零遗漏）；`C ≥ 0.50` 且不低于基线 −0.05；`B ≤ 0.40`；`M ≤ 0.10`；invalid 率 `invalid / |D| ≤ 0.10`；`A/F/R` 分母必须同为 `|D|`，晋升报告必须列出 `valid / abstain / invalid` 计数、`C/E` 与 `A/F/R` 分子分母；任一不满足即拒绝，哪怕 `Q` 上升。
5. 提升维：`ΔQ` 的 bootstrap 下界 > 0，`ΔF` 上界 ≤ 0，且仅使用滚动前向验证集；最终审计集只报告。
6. 独立性：补丁提案模型与审查模型不同；样本不得既提案又验证。
7. 确定性：在冻结输入上 gate 重跑两次结果一致（不依赖日期、随机数、`set` 迭代序）；**不要求 LLM 生成两次一致**——生成可变性由 `S` 度量。

**质量分仅可观测**：LLM 自评、模型置信度、叙述性打分、传导叙事评价只进看板，不参与任何裁决。

## 8. 冻结输入与整体版本发布

```
packages/scraper/assets/ontology/v/<n>/
  ├── ontology.yaml
  ├── rules.yaml
  ├── fixtures/            # 每个 fixture 含 snapshot.txt / snapshot.meta.json / golden
  ├── baseline.json
  └── gate.yaml            # 权重、门槛、模型集、基准、阈值、随机种子
packages/scraper/assets/ontology/current -> v/<n>     # 符号链接，原子切换
packages/scraper/output/<date>/stocks/*.json          # 结构化事件（新契约）
packages/scraper/output/<date>/stocks/*.md            # 由 JSON 渲染的 one-pager
packages/scraper/experience/ledger.jsonl              # 事件 → 事后标签
packages/scraper/experience/gaps.jsonl                # 缺口池
```

1. **冻结输入**：每次 run 写 manifest——代码 commit SHA、模型 ID/版本（可得时）、`prompt_hash`、技能版本、工具版本、所有快照 SHA-256、`gate.yaml` 版本。确定性复跑使用同一 manifest，只重放 gate，不重跑 LLM。
2. **整体发布**：本体、规则、fixtures、baseline、gate 配置作为一个版本目录一次性写入临时目录并校验，再用 `os.replace` 原子切换 `current` 符号链接；读者在 run 开始时解析一次版本并固定，运行中不跟随切换。
3. **回退**：切换 `current` 指向上一版本目录；不做旧格式兼容（编码规约 #11）。
4. 事件 ID 由业务键派生，重复消费同一事件不产生第二份记录；写盘用临时文件 + 原子替换。

## 9. 与现有系统对接

- `agent.py` / `goal_agent.py`：保留 `AgentHarness`，新增结构化输出工具（事件 JSON 写入受 gate 保护），并透传 `temperature`（修掉 §1 的失效配置）。
- 工具：`fetch_hkex`（已有 600s 超时、退避与工具降级）、`fetch_financial_news`、`fetch_url` 提供事实来源；价格标签复用 `fetch_hkex` / yfinance，并统一超时上限（§10.3）。
- 技能：`hk-stocks-alpha.md` 保留为「人读的 SOP」，规则抽到 YAML 后以 YAML 为准；技能文字不再作为唯一判定源。
- SDK：现有 `strict` 开关默认关；本设计的 gate 是 scraper 层自建的确定性闸门，不依赖 SDK 治理层全开，避免无谓迁移（AGENTS.md 核心工程原则）。

## 10. 技术规范符合性自检

### 10.1 安全设计（`convention/02-安全规约-设计.md`）

| 维度 | 结论 | 说明 |
|---|---|---|
| 凭证与密钥 | 满足 | 不新增密钥存储；LLM/行情 API Key 走既有环境变量；日志与 JSON 不落密钥 |
| 输入校验与防注入 | **部分满足** | 事件 JSON 过 schema + 类型/范围 + 白名单；快照 span 逐字比对而非执行。**风险**：外部新闻文本可含提示词注入，LLM 提案阶段仍会读到。**缓解**：提案内容不直接落盘，必须经 gate；URL 只走既有工具的协议/主机校验 |
| 最小权限 | 满足 | LLM 只能提案；写本体/规则/baseline/版本指针的工具由 gate 保护，不给通用写文件权限 |
| 依赖安全 | 满足 | 不新增运行时依赖；复用 AkShare/yfinance/aiohttp，版本锁在现有 lockfile |
| 输出编码 | 满足 | JSON 序列化落盘；渲染 one-pager 时对正文做转义，不拼命令/HTML |
| 密码学原语 | 满足 | 无密码学需求；SHA-256 仅用于快照与基线变更检测，不作签名或证据 |

### 10.2 日志与可观测性（`convention/03-日志与可观测性.md`）

| 维度 | 结论 | 说明 |
|---|---|---|
| 不打敏感信息 | 满足 | 记 `run_id` / `event_id` / 判定结论 / 快照 hash，不记正文全文、Key 或 PII |
| 结构化与级别 | **部分满足** | 设计要求的 JSON 事件日志（trace 贯穿采集→gate→审查→晋升）尚未实现，现有代码只用 `logging`。**缓解**：P0 随事件 JSON 一起落地结构化日志；此前不宣称满足 |
| 适量 | 满足 | 只在缺口、gate 判定、审查、晋升点写事件，不逐 token 记录 |

### 10.3 并发·资源·幂等（`convention/04-并发·资源·幂等.md`）

| 维度 | 结论 | 说明 |
|---|---|---|
| 资源释放 | 满足 | 文件句柄用上下文管理；版本目录与单文件均原子替换 |
| 避免竞态 | **部分满足** | 单机定时 CLI 为主；版本切换用 CAS 版本检测 + 原子符号链接。**风险**：多写者（CLI + 手工改 YAML）可能丢更新。**缓解**：写前读版本、不符即失败重试；不在临界区做行情请求 |
| 写操作幂等 | 满足 | 幂等键由 `event_id` / `patch_id`（业务键+版本）派生；重复消费结果一致；`current` 指向同一版本时切换为空操作 |
| 重试带退避 | **部分满足** | `fetch_hkex` 已有超时、退避与降级；`fetch_financial_news` 未设显式超时。**缓解**：P0 给行情/新闻调用统一超时上限与重试计数，失败写缺口池而非静默跳过 |

## 11. A–H 防翻车清单映射

| 项 | 本设计对应 | 缺口 |
|---|---|---|
| A 数据主权与可信源 | 价格与标签由代码算、字段值由快照 span 解析；LLM 只产出提案 | 当时方向来自 LLM，须靠 §7.4 双锚 + 覆盖率约束兜底 |
| B 边界与权限 | 最小工具集 + 白名单 + gate 保护写操作与版本指针 | 提案器/审查器工具集需在实现时显式收窄 |
| C 校验过滤网 | 格式/事实/逻辑/防作弊四维全部代码裁决 | 规则语义正确性无法静态证明，靠负例 + 独立审查 + 审计集 |
| D 交付对账 | 事件 JSON 字段 ↔ 快照 span 逐字/逐值对账；无来源字段进 `unmapped` | 转述类新闻溯源失败率偏高，按来源等级降级 |
| E 韧性 | 超时、重试上限、熔断、工具降级沿用 `fetch_hkex` | 新闻工具超时待补（§10.3） |
| F 可观测 | 看板指标：覆盖率/弃权率/构成漂移/一致率/命中率/逆行率/晋升率 | 实时看板为 P1；先出 JSON 事件与定期报告 |
| G 人机协同 | 自动优先；决策留痕（版本+diff+baseline+manifest）；审计集退化可冻结晋升 | 用户选择自动合入，无人工确认关卡；靠整体版本回退兜底，禁止绕过 gate 的手工写入 |
| H 多 Agent | 非目标：单 Agent SDK 定位（提案/审查是同一 Agent 的不同 run，不是多 Agent 编排） | — |

## 12. 风险与缓解

| 风险 | 缓解 |
|---|---|
| 价格被当成「判断对错」 | `decision_validity`（合规）与 `forecast_hit`（预测）分离；价格只更新经验权重（§4.5） |
| 少输出难事件即可提分 | 有效覆盖率 `C = valid / 候选集` 硬下限 + 分类完整率 `E = 1` + 弃权率/构成漂移/invalid 率上限（§7.4 第 4 条） |
| 一致但空泛的输出 | 固定模型/样本/字段集 + `rationale` 最小长度 + 字段必填 + 覆盖率硬约束（§7.2） |
| 引文存在但不能证明字段 | 快照定位 + 字段级解析比对 + 一条 quote 不支撑多字段（§5.1） |
| LLM 定评测集导致标签偏差 | 快照 + 字段映射 + 独立审查模型；审查结论不入提案（§6 步骤 5） |
| 留出集被反复晋升用熟 | 最终审计集永不参与晋升；滚动前向 + 结果边界清除（§7.3） |
| 低频 5 样本门槛统计无效 | 统一 ≥30 个 `valid` 方向样本；低频只标观察或显式池化（§7.3） |
| `invalid` 被静默排除，导致同一数据被不同指标用不同分母解释 | 互斥三分 + 统一分母 `D = valid + invalid` + 保守归零/风险计分；每次晋升披露三类计数与 `A/F/R` 分子分母（§7.1、§7.4 第 4 条） |
| 生成结果随模型/版本漂移 | 冻结 manifest；确定性仅要求 gate 重放一致，跨模型一致由 `S` 度量（§8 第 1 条、§7.4 第 7 条） |
| 部分写入导致版本不一致 | 整体版本目录 + 原子符号链接切换；读者 pin 版本（§8 第 2 条） |
| 事后归因：用事后信息写当时判断 | 只取**当时已落盘**的 `judgment` 做预测；标签计算与报告生成分离 |
| 市场制度变化让旧经验失效 | 版本化 + 权重衰减 + 审计集退化冻结自动晋升；不永久信任历史胜率 |
| 本体膨胀/别名冲突 | 补丁体积上限 + 别名冲突硬失败 + 定期合并同义节点（合并也过 gate） |

## 13. 分期落地与验收（v2 调整）

> **阻塞说明**：P1/P2 在 §4.5 标签口径、§5.1 快照与字段映射、§7 指标与门槛、§8 冻结与发布方式完成定义并通过 P0.5 验收前**不实现**。

| 阶段 | 内容 | 验收 |
|---|---|---|
| P0 | 种子本体/规则 YAML + 事件 JSON schema + 三维 gate（含字段级快照校验）+ 结构化日志 + temperature 透传 | 冻结输入下 gate 重放两次一致；quote 错位/数值不符被拦；旧 one-pager 可正常渲染 |
| P0.5（阻塞门） | 冻结 §4.5 口径、§7 权重与门槛、模型集/基准/随机种子；建立最终审计集与滚动前向切分；独立审查模型配置 | 配置评审通过；用样例人工复算 `decision_validity` / `forecast_hit` / `excess` 与代码结果一致；审计集确认不参与任何判定 |
| P1（P0.5 后） | 经验账本 + 价格标签 + 组合指标 + bootstrap CI + 滚动前向 + 看板 | 港股通流入样板跑通 T+1 入场 / T+10 标签；每次晋升同时报告 `valid / abstain / invalid` 计数、`C/E`、`|D|` 与 `A/F/R` 分子分母；审计集只出报告 |
| P2（P0.5 后） | 缺口池 + 自动提案 + 独立审查 + gate 自动晋升 + 整体版本切换 | 人为注入一条别名缺口，飞轮自动补别名且负例不退化；审计集退化可冻结晋升；回退到上一版本可复现 |

三层验证要求：每阶段改动后立即做语法检查（YAML/schema/Python linter）、功能测试（目标行为）、回归测试（既有 skill/工具/one-pager 不破坏）。

## 14. 决策记录

| 议题 | 结论 |
|---|---|
| 优化目标 | 短期方向预测的可校准性；`decision_validity` 与 `forecast_hit` 分离；传导叙事不自动评分 |
| 本体形态 | 经验链（信号/条件/传导/失效/结果），不是实体字典，也不是报告模板 |
| 代码化范围 | 来源、证据、数值、仓位、字段完备性、版本发布代码裁决；方向判断留 LLM 但结构化 |
| 一致性口径 | 固定模型集/样本集/字段集上的结构化一致，`S ≥ 0.85`；文字可不同 |
| 评测集 | LLM 起草 + 快照与字段级映射 + 独立审查模型复核；最终审计集永不参与晋升 |
| 样本门槛 | 统一 ≥30 个 `valid` 方向样本，`invalid` 不计入；低频只观察；bootstrap 下界判定提升 |
| 晋升 | gate 通过自动合入，整体版本目录原子切换 + diff + baseline 留痕 |
| 回退 | `current` 切回上一版本目录；不做旧格式兼容（编码规约 #11） |
| 落地顺序 | P0 → P0.5 定义冻结门 → P1 → P2；门未过不得实现自动晋升 |
| 提交 | 若后续提交，标题按 `type(scope): 简述 [AI]`（提交信息规约） |
