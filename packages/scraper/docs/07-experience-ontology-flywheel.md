# 股票分析经验本体与质量飞轮（设计基线 v3）

> 状态：已实现并通过本地验证。本文按「为什么 → 怎么做 → 沉淀在哪 → 现状与风险」组织，既是设计基线，也是当前落地说明。
>
> 阅读顺序：§1 定位 → §4 全貌图 → §5 契约与口径 → §6 裁决规则 → §7 运行机制 → §10 落地状态。

## 1. 定位与范围

**一句话**：把「港股新闻分析靠模型临场判断」的部分，拆成可版本化的本体/规则资产与确定性闸门；LLM 只提案，代码裁决，价格事后验证，全部结果可回归、可回退。

**目标**

- 新闻 → 带原文证据的结构化事件 → 真实价格标签 → 经验统计 → 资产晋升，形成可重复运行的闭环。
- 换模型后只要求事件 JSON 关键字段与 gate 结果一致（`S ≥ 0.85`），报告文字可不同。
- 每次分析问题都沉淀成缺口、补丁、评测样本或版本包，而不是消散在对话里。

**非目标**

- 不做实时交易、自动下单；只做研究与经验验证。
- 不做知识图谱、Web UI、通用财报解析；本体只覆盖港股事件分析经验。
- 不自动判定「传导叙事是否正确」，只检查字段完整性；语义对错交审计集与人工复核。
- 不做旧格式兼容：事件 JSON 是唯一契约，one-pager 只从它渲染（编码规约 #11）。

## 2. 背景与问题

原实现有五个结构性问题，本设计逐项收口：

1. 技能内容以散文写在 system prompt 里（`../src/harness_scraper/agent.py:141-145`），判断标准不可 diff、不可回归；→ 抽成 YAML 资产与代码 gate（§5、§6）。
2. 模型可换且 `temperature` 未透传，实际走 SDK 默认 `1.0`；→ 已透传，且一致性改由 `S` 度量（§6.2）。
3. 历史回检只查 7 天、按文件名匹配（`../src/harness_scraper/tools/read_history_report.py:74,98`）；→ 改为账本 + 滚动前向 + 最终审计集（§6.3）。
4. 「推荐度/赚钱概率」是人工先验，无样本区间与结果回写；→ 用复权超额收益重算标签（§5.5），统计写 `stats.json`。
5. v1 设计本身混淆「价格反向」与「判断错误」、允许少输出提分、双锚不足以证明事实、留出集被反复用熟、版本发布非原子；→ 分别在 §5.4、§6.1、§6.3、§8 收口。

## 3. 设计原则

- **单一可信源**：数值、价格、标签由确定性代码计算；LLM 只能产出提案。
- **边界校验**：所有 LLM 输出与工具返回都过 schema、类型/范围、白名单与快照定位。
- **双锚**：字段必须逐字回指冻结原文；结果必须由真实价格复算。
- **判断权分层**：来源/证据/数值/仓位/版本发布由代码裁决，方向与理由由 LLM 给出但必须落到结构化字段。
- **审计隔离**：最终审计集永不参与晋升判定；legacy 样本与 gate 事件物理隔离。
- **可回退**：整体版本目录 + `current` 原子切换，失败只留缺口与记录。

| FinOnto 机制 | 本设计 | 差异原因 |
|---|---|---|
| `ontology/credit_core.yaml` 财报科目本体 | 经验本体：信号/条件/传导/失效/结果 | 输入是高噪声新闻，不是结构化披露 |
| `rules/rules.yaml` 条件→动作 + 负例 | 规则 YAML + 正负例 + 经验包络 | 只代码化可判定项，不代码化方向判断 |
| 人工抄夹具、`check-source` | LLM 起草事件 JSON，代码做快照定位与字段级比对 | 新闻无人工抄录环节 |
| 人拍板 `/change`、人工重建基线 | gate 通过即自动合入，版本目录原子切换 + baseline diff | 用户选择自动合入，以留痕与回退替代签字 |
| `eval --write-baseline` / `verify.py` | 滚动前向 + 最终审计集 + bootstrap CI | 「准」由可复算标签定义，不是模型自评 |
| 模板 profile 下游消费 | one-pager 从事件 JSON 渲染 | 文字差异隔离在 `rationale` |

## 4. 信息流与数据流

### 4.1 决策信息流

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

### 4.2 落盘数据流：入库资产 vs 运行时产物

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

**经验沉淀在哪**：入库的是本体/规则/评测口径/历史语料；真正的账本、统计、缺口、版本包都是运行时产物。`gate` 与 `legacy_report` 两个账本物理隔离：legacy 只进 `stats.json` 与看板，不参与晋升回归或 golden。

### 4.3 一次每日循环时序（T+10 标签滞后）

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
    LB->>FL: 默认只生成 job.json 草稿；--auto-promote 才 flywheel --apply
    FL->>PM: 生成 YAML 补丁
    FL->>RM: 独立审查
    RM-->>FL: approve / reject
    FL->>FL: 代码 gate（别名冲突 / 负例 / ΔQ 下界 / 硬门槛）
    FL->>VER: 通过则写入 vN 并切换 current
```

实线均为自动步骤；只有 legacy 先验候选清单与人工抽查是可选人工环节。

**报告优先**：`run_goal.py` 生成 Markdown 报告时同步把工具原文落到 `HARNESS_SNAPSHOT_DIR`；`report-ingest` 只处理 `alphaN` 事件报告，用 LLM 按本体 schema 抽事件，代码 gate 用工具快照逐字定位字段，通过后才写入 `source=run_goal_report` 的隔离账本。`extract` 退化为缺口补充通道。

## 5. 资产与数据契约

### 5.1 本体节点与关系

| 节点 | 内容 | 来源 |
|---|---|---|
| `Signal` | 原技能 7 类 + 从 431 份历史报告提炼的政策/监管松绑、IPO/制度红利、业绩/财报、减持/配售，共 11 类 | `../skills/hk-stocks-alpha.md:105-118` + `output/*/stocks/*.md` 主题扫描 |
| `Condition` | 宏观三态、可执行性四字段、来源等级、禁止交易窗口 | `:77-101`、`:326-337` |
| `Transmission` | 基本面→估值、资金面→南向/外资、宏观配合（仅结构完整性校验，不自动评分） | `:354-359` |
| `Invalidator` | 判断作废条件、逆行阈值、避免「追认」 | `:234`、`:492` |
| `Outcome` | `decision_validity` / `forecast_hit` / `adverse_move` / `excess` / invalid 原因 | 代码按 §5.5 计算 |
| `Experience` | 样本区间、样本数、A/F/R、置信区间、权重 | 运行时 `stats.json` |

当前 `ontology/experience.yaml` 已显式包含 `signals`（节点身份与别名）、`nodes.transmissions/conditions/invalidators/outcomes`、`relations`（`type/from/to`）与 `macro_caps`；`rules/experience_rules.yaml` 只保留 `prompt` 与 `examples`。

```
Signal --requires--> Condition      # macro_veto / source_grade / executability / position_cap / conflict_gate / effective_date
Signal --transmits_via--> Transmission   # chain + logic 仅做结构完整性校验
Signal --invalidated_by--> Invalidator   # adverse_move（10 交易日、超额 -8%）
Signal --observed_in--> Outcome     # price_window（forecast_hit / adverse_move / excess）
```

`relations` 是声明式 YAML；gate 按 `signal → requires → condition.kind` 逐条求值，不再读取规则文件里的硬编码约束字段。别名唯一、关系目标存在（Transmission/Condition/Invalidator/Outcome）、每个信号都有 requires 与 transmits_via、约束参数类型与传导 `chain/logic` 在加载时硬失败。`Experience` 仍由运行时 `stats.json` 承载，不进 YAML；主体间/实体图谱不在原设计范围。

### 5.2 规则形态

```yaml
id: R-HKFLOW-003
version: 3
target: forecast_direction
when:
  signal: hk_stock_connect_inflow
  all: [source_grade: A, fields_complete: true, consecutive_days: ">=3"]
then:
  action: 看多
  position_cap_from: macro_veto
prompt:
  observed: "..."
  false_positive: "..."
  check: "..."
examples:
  positive: [fixture-id-1]
  negative: [fixture-id-2]
experience:
  sample_window: [2026-01-01, 2026-06-30]
  sample_count: 34
  source: "fetch_hkex + yfinance"
  metric_spec: "§5.5 / §6"
  ci: [lower, upper]
  weight: 0.83
```

规则资产必须带 `prompt`、`examples.positive/negative` 与 `experience`（`sample_window`、`sample_count`、`source`、`metric_spec`）；缺负例、缺经验四要素、别名冲突或结构不合法都在加载期硬失败，不进评测。当前 `rules/experience_rules.yaml` 为全局规则，`experience.status` 标注 `unverified` 直到飞轮真实样本积累。

### 5.3 事件 JSON 契约

```jsonc
{
  "event_id": "hkflow|00700|2026-06-13|cls-12345",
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
  "provenance": {
    "model": "...", "prompt_hash": "...", "skill_version": "...",
    "run_id": "...", "suggested_signal": "hk_stock_connect_inflow",
    "asset_version": "v000001", "rule_id": "hkflow_pause_a",
    "effective_date_required": false
  }
}
```

- 主体层：`subject.type` 仅限 stock/index/sector/policy/institution，`subject.code` 非空；不合法即按 `event_schema_invalid` 拒绝，不猜测/不补默认类型。
- 决策上下文：事件生成时在 `provenance` 冻结 `asset_version`、`rule_id`（按预注册切片首个匹配，否则父规则 `signal:<name>`）、`effective_date_required`；标签落账时复制为 `DecisionContext`（含方向/仓位/宏观/来源/弃权/生效日状态），T+10 不得按新版本重算。
- 事实层：`facts` / `evidence` / `links` / `conflicts`，必须过 gate（快照定位、字段级解析、类型/范围、引用闭合）。
- 判断层：`direction` / `position_cap` / `horizon` 是结构化字段，受 gate 约束；`rationale` 可差异但必填且 ≥20 字。
- `abstain` 必须给理由；禁止沉默跳过。
- `outcome` 不进本 JSON，由账本按 `event_id` 关联写入。

### 5.4 快照与字段级证据

1. 每条事件必须有冻结原文：`experience/snapshots/<id>/snapshot.txt` + `snapshot.meta.json`（URL、抓取时间、SHA-256、编码、字符数）。
2. `evidence` 带 `locator` 与 `snapshot_id`；gate 校验 `quote == snapshot[char_start:char_end]`，逐字相等。
3. 数值/日期字段由确定性 parser 从该 span 解析 `parsed_value`，再与 `facts` 比对；一条 quote 不支撑多个无关字段，未映射字段进 `unmapped`。
4. 多来源冲突写入 `conflicts`（`values` 与 `source_grades` 等长且 ≥2）；唯一最高来源等级优先并要求 `facts.source_grade` 与其一致；同级最高来源冲突由代码降级为「待验证」并写 `abstain_reason`。`links` 必须引用已存在且非自身的 `event_id`（引用闭合）。
5. 评测集即使由 LLM 起草，也必须满足 1–4，并由独立审查模型复核（§7）。

### 5.5 标签与可复算口径

**两个独立标签，禁止混用**：

- `decision_validity(T)`：决策时点是否合规——gate 通过 + 必填字段齐备 + 宏观/来源/仓位约束满足。纯确定性，不需要价格，回答「当时是否按规则做」。
- `forecast_hit(T+H)`：固定口径下方向预测是否命中。只更新经验权重，不回头改 `decision_validity`。
- 传导叙事正确性不进入自动指标，只检查字段存在性。

固定口径写入 `eval/gate.yaml` 并按版本冻结：

| 项 | 定义 |
|---|---|
| 决策时点 `T` | 事件 `as_of` 所在交易日，产出发生在 T 收盘后 |
| 入场价 | T+1 开盘价；T+1 停牌顺延至下一可交易开盘并记录 |
| 出场价 | T+H 收盘价，`H=10` 个交易日 |
| 复权 | yfinance 复权开/收盘（拆股+分红）；因子缺失 → `invalid`，按 §6.1 计入失败侧 |
| 基准 | 默认 `^HSI`；港股通/科技类按 `benchmark_by_signal` 取 `^HSTECH` |
| 超额收益 | `excess = (exit/entry − 1) − (bench_exit/bench_entry − 1)` |
| `forecast_hit` | 看多 `excess ≥ +2%`；看空 `excess ≤ −2%`；观望/待验证 `abstain` |
| `adverse_move` | 看多 `excess ≤ −8%`；看空 `excess ≥ +8%` |
| 有效期 | 仅 `T+1..T+H`，到期后价格不再改变标签 |
| `invalid` | 整个 H 窗口无可交易价、复权因子缺失、基准/行情重试后仍缺失；单日停牌顺延不算 invalid，进缺口池 |

> 与技能里的「价格反向 8%」不同：此处统一用复权超额收益，避免大盘波动与除权造成假信号；阈值冻结后不得在晋升过程中改动。

## 6. 指标、门槛与确定性裁决

### 6.1 三分样本与统一分母

候选集互斥三分，不得事后重分类：

- `valid`：方向为看多/看空且 §5.5 标签可计算。
- `abstain`：观望/待验证（必须带理由），不进 `A/F/R` 分母，只进弃权率。
- `invalid`：有方向但标签不可计算；不丢弃，与 `valid` 构成统一方向分母 `D = valid + invalid`。

统一计分：`hit` 在 valid 中按阈值记 1、invalid 记 0；`adverse` 在 valid 中按阈值记 1、invalid 也记 1（不可评测按风险失败计）；`excess_for_score` 取 valid 真实 `excess`（截断 ±20%），invalid 取 `−2%`。缺价格不得改善任何分数。

### 6.2 指标与一致率

- `C` 有效覆盖率 = `valid` / 候选集总数；弃权与无效不进分子。
- `E` 分类完整率 = `(valid + abstain + invalid)` / 候选集总数，必须为 1；否则表示样本被静默丢弃。
- `B` 弃权率 = `abstain` / `(valid + abstain + invalid)`。
- `M` 样本构成漂移 = 新样本在 `signal × source_grade` 上与锁定基线的总变差距离。
- `A` 命中率 = `Σhit / |D|`；`F` 逆行/不可评测率 = `Σadverse / |D|`；`R` 超额收益均值 = `Σexcess_for_score / |D|`。
- `S` 结构化一致率：固定 3 个模型 × 固定样本集 × 固定字段集上的完全一致比例；`rationale` 不参与相等比较，但必须非空且 ≥20 字；`S ≥ 0.85` 方可晋升。
- `Q = 0.25·A + 0.25·norm(R) + 0.30·S − 0.20·F`，权重在配置中；`Q` 提升只是必要条件，不是充分条件。

每次晋升报告必须列出 `valid / abstain / invalid`、`C/E`、`|D|`、`A/F/R` 分子分母与 invalid 率；三者分母必须同为 `|D|`。

### 6.3 门槛、置信区间与审计集

- 自动晋升要求 **≥30 个 `valid` 方向样本**；低频信号不足只标观察，允许显式 `pool_key` 合并后仍须 ≥30。
- 配对 bootstrap 1000 次（固定种子）取 95% 区间；`ΔQ` 下界 > 0 且 `ΔF` 上界 ≤ 0 才允许晋升。
- 滚动前向：以最新非审计样本 `as_of` 为验证窗终点，`validation_days` 为验证窗长度，末尾 `boundary_clear_days` 为边界清除区；窗口配置与版本随晋升 job 固定。
- 最终审计集永不参与提案/训练/晋升：固定夹具 4 条写入 `audit_event_ids`；实时事件按 `sha256(audit_salt|event_id)` 落入 `audit_ratio` 的确定性分桶永久归 audit（不随日期过期），只出报告；每次晋升后对审计集做配对 bootstrap，连续 3 次（`audit_degradation_runs`）退化（下界 < 0）写 `frozen.json` 冻结后续晋升，历史写入 `audit_history.json`。

### 6.4 gate 硬条件

1. 格式维：schema、版本递增、别名唯一、正负例齐备、快照与 locator 齐备。
2. 事实维：quote 逐字命中快照 span；`parsed_value` 与 `facts` 一致；价格标签按 §5.5 代码计算；冲突已按来源等级处理。
3. 逻辑维：负例仍被拒绝、既有基线样本不退化、仓位不突破否决层、引用闭合。
4. 防作弊维：`E = 1`；`C ≥ 0.50` 且不低于基线 −0.05；`B ≤ 0.40`；`M ≤ 0.10`；invalid 率 ≤ 0.10；`A/F/R` 分母同为 `|D|`。任一不满足即拒绝，哪怕 `Q` 上升。
5. 提升维：`ΔQ` bootstrap 下界 > 0、`ΔF` 上界 ≤ 0，且只用滚动前向验证集；最终审计集只报告。
6. 独立性：提案模型与审查模型不同；样本不得既提案又验证。
7. 确定性：冻结输入上 gate 重跑两次一致；不要求 LLM 生成两次一致，生成可变性由 `S` 度量。

**质量分仅可观测**：LLM 自评、模型置信度、叙事评价只进看板，不参与裁决。

## 7. 飞轮运行机制

| 步骤 | 命令 / 模块 | 输入 | 输出 |
|---|---|---|---|
| 生成约束 | `run_goal.py` / `build_asset_prompt` | 本体/规则 YAML | 注入 system prompt + 资产 digest |
| 原文冻结 | 工具层 `save_tool_snapshot` | `fetch_hkex` / `fetch_financial_news` 输出 | `experience/snapshots/tool/` |
| 报告摄取 | `report-ingest` | `alphaN` 报告 + 工具快照 | `report_events/`、`run_goal_ledger.jsonl` |
| 缺口捕获 | `extract` / `capture_gaps` | 新闻原文、gate 拒绝 | 事件 JSON 或 `gaps.jsonl` |
| 价格标签 | `label-pending` | 满 10 交易日的事件、yfinance | `ledger.jsonl`、`stats.json`、晋升草稿；默认不自动晋升 |
| 任务生成 | `build_promotion_jobs` | 新标签 + 开放缺口 | `promotions/**/job.json` + 冻结基线 |
| 提案 | `flywheel` → 提案模型 | 缺口 + 当前资产 | `PatchArtifact` |
| 审查 | 审查模型 | 补丁 | `ReviewVerdict` |
| 裁决 | 代码 gate | 补丁 + 基线 + 审计集 | 通过/拒绝 |
| 晋升 | 版本目录 | 通过的补丁 | `vN` + `current` 原子切换 |
| 看板 | `dashboard` | 账本/统计/缺口/版本 | `DASHBOARD.md`（只读） |

模型标识来自运行环境：`HARNESS_LLM_MODEL` 指定提案模型，`HARNESS_LLM_REVIEWER_MODEL` 指定审查模型，未设置才回退 `eval/gate.yaml`。CI 的 URL 与 Key 全部来自 GitHub Secrets（`LLM_GO_BASE_URL` / `LLM_GO_API_KEY`）。审查者身份由环境强制注入，模型自称不予采信；配置仍要求两者不同。

## 8. 冻结输入与版本发布

```
packages/scraper/assets/ontology/v<N>/
  ├── ontology.yaml
  ├── rules.yaml
  ├── gate.yaml
  └── baseline.json
packages/scraper/assets/ontology/current -> v<N>
packages/scraper/experience/snapshots/<id>/
packages/scraper/output/<date>/stocks/*.json
packages/scraper/experience/ledger.jsonl
packages/scraper/experience/legacy_ledger.jsonl
packages/scraper/experience/gaps.jsonl
```

1. 每次 run 写 manifest：代码 commit SHA、模型 ID/版本、`prompt_hash`、技能版本、工具版本、快照 SHA-256、`gate.yaml` 版本；确定性复跑只重放 gate。
2. 本体、规则、gate 配置、baseline 作为一个版本目录整体写入临时目录并校验，再用 `os.replace` 原子切换 `current`；**运行时（`run_goal.py` / CLI 默认）统一读取 `current`，源 `ontology/`、`rules/`、`eval/` 只作初始化种子**；读者在 run 开始时 pin 版本。
3. 回退＝把 `current` 指回上一版本目录；不做旧格式兼容。
4. 事件 ID 与 `patch_id` 由业务键派生，重复消费不产生第二份记录；写盘用临时文件 + 原子替换。

## 9. 与现有系统对接

- `agent.py` / `goal_agent.py`：保留 `AgentHarness`，`temperature` 已透传；`GoalAgent` 新增 `asset_prompt`，`run_goal.py` 在港股技能启动时从 YAML 投影紧凑提示词并记录 digest。
- 抓取工具：`fetch_hkex` / `fetch_financial_news` 在 `HARNESS_SNAPSHOT_DIR` 配置时同步落原文快照，供报告字段回指。
- 数据源：`fetch_hkex` / `fetch_financial_news` / `fetch_url` 提供事实来源；价格标签用 yfinance（§11.3 仍有超时缺口）。
- 技能：`hk-stocks-alpha.md` 已重写为精简人读 SOP，保留治理 frontmatter、工作流步骤与报告骨架；重复的信号矩阵/宏观否决/来源等级/可执行性阈值改为引用 YAML，冲突时以 YAML 为准。
- SDK：`strict` 默认关；本设计的 gate 是 scraper 层自建确定性闸门，不依赖 SDK 治理层全开。
- CI：`.github/workflows/daily-intelligence.yml` 拆成 `scrape-and-send` 与 `experience-flywheel` 两个 job。`workflow_dispatch` 的 `mode` 可选 `all` / `scrape` / `flywheel`，支持只跑飞轮；定时触发跑两者。抓取 job 把工具快照作为 artifact 上传，飞轮 job 下载后再做报告摄取；独立飞轮 run 没有快照时跳过摄取，只跑账本/统计/晋升。两个 job 分别提交报告与飞轮状态，避免 commit 冲突。

## 10. 落地状态与验证

| 阶段 | 提交 | 已落地 |
|---|---|---|
| P0 | `c4391cbd` | 事件契约、快照、种子本体/规则、三维 gate、结构化日志、temperature 透传 |
| P0.5 | `134acfb5` | 冻结标签口径、滚动前向、审计集隔离、`compute-labels` |
| P1 | `aba723e4` | 幂等账本、A/F/R 与计数、bootstrap CI、`ledger-apply` / `experience-report` |
| P2 | `f934a432` | 缺口池、自动提案、独立审查、晋升门禁、版本目录与回退 |
| LLM / 兼容 | `042eb1e0` | 双模型调用、审查身份强制注入、Python 3.10 兼容 |
| 闭环 | `a5fceba3`、`1dd97759` | 缺口自动回流、`flywheel` 串联、跨模型 `S` 计算 |
| 看板 | `839e2aa7` | 只读 Markdown 看板 |
| 每日端点 | `4d6977e4` | `extract` / `label-pending`，真实模型与 yfinance 联通验证 |
| 节点扩充 | `3d221d28` | 从历史报告提炼 4 类信号，本体扩到 11 类 |
| 反馈闭环 | `69e47cc7` | gate 拒绝自动入缺口、经验统计、`label-pending` 生成晋升任务（自动晋升现已默认关闭） |
| CI / 双模型 | `c5fe3a71` | workflow 新增飞轮步骤，URL/Key/双模型全用 Secrets |
| 历史报告导入 | `4b09696a` | 先验自动合并、legacy 账本物理隔离、分层统计 |
| 图表 | `bf03a83f` | 本文 §4 三张图 |
| 报告资产化 | `5822f443` | 生成前 YAML 投影注入、工具层快照落盘、`report-ingest` 处理 alphaN 报告并写入隔离账本 |
| Phase 1 关系资产化 | `82803e7` | 本体新增 `nodes.conditions/invalidators/outcomes` 与显式 `relations`；gate 按关系逐条求值 |
| Phase 2 夹具与基线 | `1fbeae9` | `eval/fixtures.jsonl`（40 正例含 4 条最终审计 + 7 负例）、`eval/baseline.json`、`eval-fixtures` 命令；晋升支持 fixture 模式（负例与 ΔQ 基于夹具，审计集独立裁决健康度） |
| Phase 3 抽取韧性与 Manifest | `2466a6e` | JSON 数组解析失败带错误反馈重试；`stats.json` 增加三类计数/Wilson 区间/半衰期权重/input digest；run manifest + `replay`；版本目录纳入 `fixtures.jsonl`、新增 `rollback` CLI |
| Phase 4 验收观测 | `8955246` + `fc22441` | `run_metrics.jsonl`（extract/report-ingest/label-pending 的候选/接受/打标/晋升/错误码）；`acceptance` 摘要与看板「运行验收」；`consistency --out` 与 `label-pending --consistency-file` 注入真实 `S` |
| 技能重写 | `5822f443` | `hk-stocks-alpha.md` 精简为 SOP：去重判断标准、保留治理 frontmatter/workflow/报告骨架，资产单一来源 |
| 设计收口 | 本轮 | `Transmission` 节点与 `transmits_via`；冲突按来源等级裁决/同级降级；`links` 引用闭合；审计连续 3 次退化冻结；规则经验四要素校验；`consistency-run` 按冻结夹具 ID 跑三模型并回传晋升 |
| 规则级基础 | 本轮 | 永久哈希审计队列 + 滚动验证窗；事件 provenance 冻结决策上下文、`rule_id`、资产版本；账本 `DecisionContext`；4 个预注册切片与 `observing` 统计/向父信号收缩 |

**验证基线**：`pytest packages/scraper/tests -q` 92/92 通过；盘点范围 `experience` / `cli.py` / 相关测试 ruff 通过；mypy 仅剩仓库原有的 `yaml` stub 缺失（`config.py` 同样存在），非本次引入。

**边界与残余风险**：

- 静态看板已做，实时流式看板未做；看板只读不裁决。
- `consistency-run` 按 `gate.yaml` 的 `metrics.consistency_fixture_ids` 冻结样本跑三模型并写 `experience/consistency.json`；`label-pending --auto-promote` 仅在存在待裁决 job 时自动触发（无候选不调用模型），真实网关运行结果仍待首次执行验证。
- 审计集切分与阈值由配置冻结；审计退化冻结已按连续 3 次晋升实现；统计功效尚未用真实长周期数据验证。
- 历史报告严格样本几乎为空（A 级来源 + 单一代码仅 1 份且信号归类有噪声），legacy 实际只提供先验；已验证经验需靠每日流水线积累。
- 低频信号样本不足 30 时只标观察；golden 仍由 LLM 起草，靠双锚与独立审查约束偏差。
- 自动晋升：CLI 默认关闭，每日 Action 以 `--auto-promote` 运行；只有通过审查、负例/夹具、硬门槛与 ΔQ 的候选才会切换版本。晋升成功把原缺口标 `resolved`，失败累计 `attempts/last_error`，2 次后标 `rejected`；正常策略型 gate 拒绝直接 `rejected` 入池。工具快照为原始内容，交易日按 `^HSI` 日历计算。
- Go 网关不接受 `deepseek-flash`，冻结配置保留 `opencode-go/deepseek-v4.1-flash`；提案用 `opencode-go/hy4-flash`。

## 11. 技术规范符合性自检

### 11.1 安全设计（`convention/02-安全规约-设计.md`）

| 维度 | 结论 | 说明 |
|---|---|---|
| 凭证与密钥 | 满足 | 密钥来自环境变量/GitHub Secrets；日志与 JSON 不落密钥 |
| 输入校验与防注入 | **部分满足** | 事件 JSON 过 schema、类型/范围、白名单；快照 span 逐字比对。**风险**：新闻文本可含提示词注入。**缓解**：提案不直接落盘，必须过 gate；URL 走既有工具校验 |
| 最小权限 | 满足 | LLM 只能提案；写资产/版本指针由 gate 保护 |
| 依赖安全 | 满足 | 不新增运行时依赖，复用 AkShare/yfinance/aiohttp，版本锁在 lockfile |
| 输出编码 | 满足 | JSON 序列化落盘；one-pager 渲染做转义 |
| 密码学原语 | 满足 | 无密码学需求；SHA-256 仅用于变更检测，不作签名 |

### 11.2 日志与可观测性（`convention/03-日志与可观测性.md`）

| 维度 | 结论 | 说明 |
|---|---|---|
| 不打敏感信息 | 满足 | 记 `run_id` / `event_id` / 判定 / 快照 hash，不记正文、Key 或 PII |
| 结构化与级别 | 满足 | gate 事件以 JSONL 落盘，`run_id` 贯穿采集→gate→审查→晋升；看板为静态只读 |
| 适量 | 满足 | 只在缺口、gate 判定、审查、晋升点写事件，不逐 token 记录 |

### 11.3 并发·资源·幂等（`convention/04-并发·资源·幂等.md`）

| 维度 | 结论 | 说明 |
|---|---|---|
| 资源释放 | 满足 | 文件句柄用上下文管理；版本目录与单文件均原子替换 |
| 避免竞态 | **部分满足** | 单机定时 CLI 为主，版本切换用 CAS + 原子符号链接。**风险**：多写者手工改 YAML 可能丢更新。**缓解**：写前读版本，不符即失败重试；临界区不做行情请求 |
| 写操作幂等 | 满足 | 幂等键由 `event_id` / `patch_id` 派生；重复消费结果一致；`current` 指向同版本时为空操作 |
| 重试带退避 | **部分满足** | `fetch_hkex` 已有超时、退避与降级；`fetch_financial_news` 未设显式超时。**缓解**：统一超时上限与重试计数，失败写缺口池 |

## 12. A–H 防翻车清单映射

| 项 | 本设计对应 | 缺口 |
|---|---|---|
| A 数据主权与可信源 | 价格与标签由代码算，字段值由快照 span 解析；LLM 只提案 | 当时方向来自 LLM，靠 §6.4 双锚 + 覆盖率约束兜底 |
| B 边界与权限 | 最小工具集、白名单、gate 保护写操作与版本指针 | 提案器/审查器工具集需在实现时显式收窄 |
| C 校验过滤网 | 格式/事实/逻辑/防作弊四维全部代码裁决 | 规则语义正确性无法静态证明，靠负例 + 独立审查 + 审计集 |
| D 交付对账 | 事件字段 ↔ 快照 span 逐字/逐值对账；无来源字段进 `unmapped` | 转述类新闻溯源失败率偏高，按来源等级降级 |
| E 韧性 | 超时、重试上限、熔断、工具降级沿用 `fetch_hkex` | 新闻工具超时待补（§11.3） |
| F 可观测 | 看板展示覆盖率、弃权率、漂移、一致率、命中率、逆行率、晋升率 | 实时看板未做；当前为静态只读 |
| G 人机协同 | 自动优先；版本+diff+baseline+manifest 留痕；审计退化冻结晋升 | 用户选择自动合入；靠版本回退兜底，禁止绕过 gate 的手工写入 |
| H 多 Agent | 非目标：单 Agent SDK 定位，提案/审查是同一 Agent 的不同 run | — |

## 13. 风险与缓解

| 风险 | 缓解 |
|---|---|
| 价格被当成判断对错 | `decision_validity` 与 `forecast_hit` 分离，价格只更新经验权重（§5.5） |
| 少输出难事件提分 | `C` 硬下限 + `E = 1` + 弃权率/漂移/invalid 率上限（§6.4） |
| 一致但空泛的输出 | 固定模型/样本/字段集 + `rationale` 最小长度 + 字段必填（§6.2） |
| 引文不能证明字段 | 快照定位 + 字段级解析 + 一条 quote 不支撑多字段（§5.4） |
| LLM 定评测集导致标签偏差 | 快照 + 字段映射 + 独立审查模型；legacy 账本隔离（§10） |
| 留出集被用熟 | 最终审计集永不参与晋升；滚动前向 + 结果边界清除（§6.3） |
| 低频小样本门槛无效 | 统一 ≥30 `valid`，低频只观察或池化（§6.3） |
| invalid 被静默排除 | 三分互斥 + 统一 `D` + 保守归零/风险计分 + 报告披露（§6.1） |
| 生成结果随模型漂移 | 冻结 manifest；gate 重放一致，`S` 度量跨模型一致（§6.4、§8） |
| 部分写入导致版本不一致 | 整体版本目录 + 原子符号链接 + 读者 pin 版本（§8） |
| 事后归因 | 只取当时已落盘的 `judgment` 做预测；标签计算与报告生成分离 |
| 制度变化让旧经验失效 | 版本化 + 审计集退化冻结 + 不永久信任历史胜率 |
| 本体膨胀/别名冲突 | 补丁体积上限 + 别名冲突硬失败 + legacy 别名需 5 份报告支撑 |
| legacy 样本分类噪声 | legacy 只进统计与看板，不参与晋升回归或 golden（§4.2） |

## 14. 决策记录

| 议题 | 结论 |
|---|---|
| 优化目标 | 短期方向预测的可校准性；`decision_validity` 与 `forecast_hit` 分离；传导叙事不自动评分 |
| 本体形态 | 经验链（信号/条件/传导/失效/结果），不是实体字典或报告模板 |
| 代码化范围 | 来源、证据、数值、仓位、字段完备性、版本发布由代码裁决；方向判断留 LLM 但结构化 |
| 一致性口径 | 固定模型/样本/字段集上的结构化一致，`S ≥ 0.85`；文字可不同 |
| 模型来源 | 运行环境 `HARNESS_LLM_MODEL` / `HARNESS_LLM_REVIEWER_MODEL` 优先，回退 `eval/gate.yaml`；CI 用 Secrets |
| 评测集 | LLM 起草 + 快照与字段级映射 + 独立审查复核；最终审计集永不参与晋升 |
| 样本口径 | 统一 `D = valid + invalid`，三类计数与分子分母随每次晋升披露 |
| 样本门槛 | ≥30 个 `valid`，`invalid` 不计入；低频只观察；bootstrap 下界判定提升 |
| legacy 口径 | 先验自动合并；严格样本只要 A 来源 + 单一代码 + 日期 + 完整价格；隔离账本，不进 golden |
| 晋升 | gate 通过自动合入，整体版本目录原子切换 + diff + baseline 留痕 |
| 回退 | `current` 切回上一版本；不做旧格式兼容（编码规约 #11） |
| 落地顺序 | P0 → P0.5 定义冻结门 → P1 → P2 → CI/legacy 增强；门已通过，全部实现 |
| 主体边界 | 主体只作事件标签 `{type, code}`，非法类型/空代码严格拒绝，不静默归类；不做主体图谱 |
| 当前经验层级 | 事件契约是永久主干，经验粒度从信号级/切片观测升级到规则级（§15.0）；当前只完成信号级统计与固定夹具回归晋升，真实 T+10 标签暂只进统计/看板，规则级经验待真实前向样本达标后启用（§15） |
| 提交 | 标题按 `type(scope): 简述 [AI]`（提交信息规约） |

## 15. 后续演进：信号级经验 → 规则级经验（待跟进）

### 15.0 定位：事件契约与规则经验是两层，不是替换

- **事件契约是永久主干**：`EventDocument` 的事实、证据、判断、快照、价格结果与审计隔离不随经验升级而废弃；任何规则经验都必须挂在事件实例上，才能做逐字证据、T+10 结果复核与审计隔离。
- **升级的是经验粒度**：当前为信号级/预注册切片观测，将来在真实前向样本达标后升级为规则级经验包络（`rule_id` 样本区间、A/F/R、区间、权重）；规则经验先影响提示词/排序，稳定后才可能窄化为确定性 condition。
- 因此不是「事件型本体 → 规则型本体」换掉，而是：
  `事件契约（不变） + 信号级经验（当前） → 事件契约（不变） + 规则级经验（将来）`。
- 不新建知识图谱，不绕过事件证据与 code gate；规则级也不替代事件级 `decision_validity / forecast_hit / adverse_move / excess` 标签。

**当前判断**：原设计的经验链方向仍成立，但现阶段真正落地的是「信号级经验 schema + 确定性 gate + 固定夹具回归 + 实时观测账本」；规则级 `experience` 目前只是结构占位（`unverified`），自动晋升的 `ΔQ` 来自固定 fixture，真实 T+10 标签尚未参与晋升。不要通过增加节点/图谱掩盖这一点。

### 15.1 目标定义

规则级经验是**由决策时上下文切分出的经验包络**，不是 LLM 生成的一堆 `if` 硬规则：

- 规则键 `rule_id` 由预注册切片派生，例如 `signal × macro_direction × source_grade`；
- 每条规则记录样本区间、有效样本数、`valid/abstain/invalid`、`A/F/R`、置信区间、衰减权重；
- 规则经验先影响提示词/排序/经验权重；只有验证稳定且对应明确风险条件时，才升级为代码执行的确定性 `Condition`；
- 方向判断仍由 LLM 提出并结构化，统计结论不能直接改写硬约束。

### 15.2 现在可做（只打基础，不改裁决口径）

1. **真实 CI 验收**：手动触发 `workflow_dispatch`，确认运行时读取 `assets/ontology/current`、`manifest` 记录资产摘要、晋升后下一次运行使用新版本、按需 `consistency-run` 与缺口状态符合预期。
2. **决策时上下文入账**：在标签/账本记录创建时冻结 `rule_id`、`asset_version`、`gate_version`、`signal`、`source_grade`、`macro_direction`、`position_cap`、`direction`、`abstain`、是否要求/具备 `effective_date`、事件时间。必须当时写入，禁止用新 gate 版本事后回算旧事件。
3. **预注册少量规则切片**：先定义 2–4 个固定切片（如 `hkflow / macro=pause / source=A`、`hkflow / macro=cut_cycle / source=A`）；只用本体已有离散字段，不做金额分桶、连续天数、笛卡尔积或自动规则挖掘。
4. **统计分层只观测**：`stats.json`/看板增加规则切片 `observing` 视图；真实样本不足时向信号级均值收缩，不参与晋升。`S` 暂保持全局/信号级，不为少量切片单独计算。
5. **fixture 回归与真实经验隔离**：fixture 继续只负责「不把已会的东西改坏」；真实 T+10 标签单独累计，先观测，达到门槛后再接入晋升 `ΔQ`。
6. **缺口终态保持**：正常策略型 gate 拒绝直接 `rejected`；有候选的自动晋升成功 `resolved`、失败 2 次 `rejected`；无候选的 `alias_unmapped` 仍明确留在 open，不伪装闭环。

### 15.3 将来可做（真实数据达标后）

1. **规则级统计与验证**：单个 `rule_id` 至少 30 个 `valid` 方向样本；使用滚动前向验证、时间衰减、分层收缩（向父信号）、配对 bootstrap；最终审计集继续只报告、不参与选择。
2. **双门槛晋升**：fixture golden/负例不退化 **且** 真实滚动验证集相对父信号 `ΔQ` 下界 > 0、`ΔF` 上界 ≤ 0，再加覆盖率/无效样本/一致性硬门槛与未冻结检查；不满足继续积累，不降低门槛。
3. **规则经验落盘**：达到门槛后将经验包络写入规则资产（`experience` 四要素 + 区间/权重）；LLM 只能提案，独立审查与代码 gate 裁决；先影响提示词/排序，稳定后再考虑窄化为确定性 `Condition`。
4. **按证据扩展结构**：只有当某个 gate 明确需要时，才增加窄主体关系（如个股→板块/指数）；继续不做全量知识图谱。别名缺口可在有真实支撑后补确定性修复入口。
5. **失效条件/期限演进**：只有单信号和对应切片都有足够样本、且不同期限切片通过前向验证，才评估调整 `adverse_move / horizon`；当前固定 10 交易日、-8% 不提前改。
6. **更细模型一致性**：单切片样本充足后，再评估是否把 `S` 拆到规则级；在此之前保持全局固定模型/固定夹具一致性。

### 15.4 明确不做

- 不做自动规则挖掘/决策树生成，不按小样本切分规则；
- 不让 LLM 直接把统计结论改写成硬 gate；
- 不用新 gate 版本回算历史事件伪造规则经验；
- 不为规则级经验新增队列、数据库或常驻服务；
- 不做主体图谱，不恢复每日全量三模型调用。

### 15.5 升级验收标准

- 账本中每条新标签都有不可变的决策上下文与 `rule_id`；
- 规则切片可展示样本数/区间/状态（`observing`），且不影响当前 gate；
- 当某切片达标并晋升后，fixture 回归、真实前向 `ΔQ`、审计隔离与版本切换都有留痕；
- 下一次运行确实读取新版本，且 `acceptance` / `manifest` 能看出规则经验已生效。


### 15.6 本轮实现状态

- 已实现：永久审计分桶（`audit_ratio` / `audit_salt` / 显式 `audit_event_ids`，不再依赖会过期的 `audit_start`）与单窗滚动验证；
- 已实现：事件 provenance 的 `asset_version` / `rule_id` / `effective_date_required`，标签账本 `DecisionContext`；
- 已实现：规则资产 `slices` 预注册 4 个切片并校验，`rule_id` 抽取时冻结；
- 已实现：`stats.json` 与看板规则切片 `observing` 统计及向父信号收缩，不参与晋升；
- 已补：金额解析支持 `亿/万/亿港元/HKD/千分位/M/B/K`，日期支持 `- / .` 与中文年月日；金额单位 `HKD/M/B/K` 明确换算；`quote_not_parseable` 带字段名；提示词要求单金额 quote、目标价区间不得混写；信号先规范化再匹配 `rule_id`；切片非法/重复与 dashboard 规则区已有单测。
- 已补：原文仅月-日（如 `12-22` / `12月22日`）的日期证据用 `date_month_day_v1` 按事件年份补全，gate 用 `facts.event_date` 年份复算，避免把四位年份缺失误判为不可解析。
- 已补：stock 主体代码规范化为 5 位港股代码（`2513.HK` → `02513`，非数字/超长拒绝 `subject_code_invalid:stock`）；提示词要求 stock 缺码不输出，非 stock 用原文指数代码/固定简称；缺失错误带主体类型 `subject_code_missing:<type>`。
- 已补：`SnapshotMeta` 接纳工具快照的 `tool/session_id` 元数据（修复 `snapshot_unreadable`）；报告摄取优先匹配包含全部 quote 的工具快照，提示词明确 evidence 只能逐字引用快照片段、不得引用报告正文。
- 待做/持续：真实 CI 复验新错误分布、真实样本达到门槛后再接入规则级 ΔQ/双门槛。
