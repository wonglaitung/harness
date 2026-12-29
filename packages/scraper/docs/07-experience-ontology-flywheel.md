# 股票分析经验本体与质量飞轮（设计基线 v4）

> 状态：核心闭环已实现，并在 GitHub Actions 完成真实运行验证（2026-12-22）。本文是**唯一设计基线 + 当前落地说明**；阅读顺序：§1 定位 → §2 全貌 → §3 契约 → §4 裁决 → §5 运行 → §6 现状 → §7 演进。

## 1. 定位与范围

**一句话**：把「港股新闻分析靠模型临场判断」改为可版本化本体/规则资产 + 确定性 gate；LLM 只提案，代码裁决，真实价格事后验证，结果可回归、可回退。

**目标**
- 新闻 → 带原文证据的结构化事件 → 真实价格标签 → 经验统计 → 资产晋升，形成可重复闭环。
- 换模型只要求事件 JSON 关键字段和 gate 结果一致（`S ≥ 0.85`），报告文字可不同。
- 问题沉淀为缺口、补丁、评测样本或版本包，而不是消散在对话里。

**非目标**
- 不做实时交易、自动下单、Web UI、通用财报解析、全量知识图谱。
- 不自动判定「传导叙事是否正确」，只做结构完整性校验；语义交审计集与人工复核。
- 不做旧格式兼容：事件 JSON 是唯一契约，one-pager 只从它渲染（编码规约 #11）。

### 1.1 两层边界：事件契约 vs 经验层级

- **事件契约是永久主干**：`EventDocument` 的事实、证据、判断、快照、价格结果、审计隔离不随经验升级废弃；规则经验必须挂在事件实例上。
- **升级的是经验粒度**：当前为信号级统计 + 预注册规则切片观测；真实前向样本达标后升级为规则级经验包络（`rule_id` 样本区间、A/F/R、区间、权重）。
- 不是「事件型本体 → 规则型本体」替换，而是：
  `事件契约（不变） + 信号级经验（当前） → 事件契约（不变） + 规则级经验（将来）`。

### 1.2 设计原则

- **单一可信源**：数值、价格、标签由确定性代码计算；LLM 只提案。
- **边界校验**：所有 LLM 输出与工具返回都过 schema、类型/范围、白名单、快照定位。
- **双锚**：字段逐字回指冻结原文；结果由真实价格复算。
- **判断权分层**：来源/证据/数值/仓位/字段完备性/版本发布由代码裁决；方向与理由由 LLM 给出但必须结构化。
- **审计隔离**：永久审计集不参与提案/训练/验证/晋升。
- **可回退**：整体版本目录 + `current` 原子切换；失败只留缺口与记录。

## 2. 全貌

### 2.1 资产与数据流

```mermaid
flowchart LR
    subgraph A[入库资产]
        CUR["assets/ontology/current → vN<br/>ontology/rules/gate"]
        SEED["ontology/ · rules/ · eval/<br/>初始化种子"]
        MD["output/**/stocks/*.md<br/>历史语料"]
    end
    subgraph R[运行时产物]
        SNAP["experience/snapshots"]
        REP["report_events/"]
        EVT["output/日期/stocks/*.json"]
        REJ["rejected/*.json"]
        GAP["gaps.jsonl"]
        LED["ledger.jsonl"]
        LLEG["legacy_ledger.jsonl"]
        STAT["stats.json"]
        JOB["promotions/**/job.json"]
        DASH["DASHBOARD.md"]
    end
    SEED -. 初始化 v1 .-> CUR
    MD --> LLEG
    CUR --> SNAP
    CUR --> EVT
    CUR --> REP
    SNAP --> REP
    SNAP --> EVT
    EVT --> REJ --> GAP
    EVT --> LED
    REP --> LED
    LED --> STAT
    LED --> JOB
    GAP --> JOB
    JOB --> CUR
    STAT --> DASH
    CUR --> DASH
```

**落盘原则**：运行时统一读 `packages/scraper/assets/ontology/current/`；源 `ontology/`、`rules/`、`eval/` 只作初始化种子。`gate` 与 `legacy_report` 两个账本物理隔离：legacy 只进 `stats.json` 与看板，不参与晋升或 golden。

### 2.2 每日飞轮时序

```mermaid
sequenceDiagram
    participant CI as GitHub Actions
    participant RG as run_goal.py
    participant EX as report-ingest / extract
    participant G as gate
    participant LB as label-pending
    participant S as consistency-run
    participant FL as flywheel
    participant VER as 版本目录

    CI->>RG: 生成报告 + 工具快照 artifact
    CI->>EX: report-ingest / extract
    EX->>G: 事件 JSON 过三维 gate
    G-->>EX: 通过落事件 / 拒绝落缺口
    EX-->>CI: manifest + report_events/events
    CI->>LB: label-pending --auto-promote
    LB->>LB: T+10 标签 → ledger/stats
    LB->>S: 有待裁决 job 时按需跑冻结夹具 S
    LB->>FL: 新标签+开放缺口，及 open job 重试
    FL->>FL: 提案 → 独立审查 → code gate
    FL->>VER: 通过写 vN 并原子切换 current
    LB->>CI: dashboard / run_metrics / gap 终态
```

- `run_goal.py` 生成 alphaN Markdown 报告，同时把工具原文落到工具快照目录。
- `report-ingest` 处理 alphaN 报告，证据只能逐字引用工具快照；`extract` 是快讯补充入口，两者共用同一 gate 与账本。
- 自动晋升只在 `--auto-promote`（每日 Action 已开启）下运行；只有通过审查、负例/夹具、硬门槛、ΔQ 的候选才会切版本。

## 3. 资产与数据契约

### 3.1 版本化资产

```
packages/scraper/assets/ontology/
  ├── current -> v/000001
  └── v/<N>/
      ├── ontology.yaml
      ├── rules.yaml
      ├── gate.yaml
      └── baseline.json
```

- 每次 run 写 `experience/manifest.json`：代码 commit、模型、prompt hash、技能版本、工具版本、快照 SHA-256、gate 版本、资产 digest、事件路径与 SHA-256。
- 晋升把候选资产写入临时版本目录，校验后原子切换 `current`；回退把 `current` 指回旧目录。读者在 run 开始时解析并 pin `current`。
- 事件 ID、`patch_id` 由业务键派生；写盘使用临时文件 + 原子替换，同 `event_id` 重复消费不产生第二条记录。

### 3.2 本体节点与关系

| 节点 | 内容 | 来源/承载 |
|---|---|---|
| `Signal` | 11 类信号 + 别名（港股通流入、回购、版号、指数纳入、板块共振、投行评级、牛熊证、政策松绑、IPO 扩容、业绩、减持/配售） | `ontology.yaml` 的 `signals` |
| `Condition` | 宏观否决、来源等级、可执行性字段、仓位上限、冲突闸门、生效日要求 | `ontology.yaml` 的 `nodes.conditions` |
| `Transmission` | 每信号一条 `chain/logic`（传导链只做结构完整性，不评分） | `ontology.yaml` 的 `nodes.transmissions` |
| `Invalidator` | `adverse_move`：10 交易日、超额 `-8%` | `nodes.invalidators` |
| `Outcome` | `price_window`：`forecast_hit / adverse_move / excess` | `nodes.outcomes` + 代码计算 |
| `Experience` | 样本区间、样本数、A/F/R、Wilson 区间、衰减权重、规则切片观测 | 运行时 `stats.json`，不硬编码进 YAML |

```
Signal --requires--> Condition
Signal --transmits_via--> Transmission
Signal --invalidated_by--> Invalidator
Signal --observed_in--> Outcome
```

- `relations` 显式声明 `from/to`；加载时校验别名唯一、关系目标存在、每信号至少一条 `requires` 和 `transmits_via`、条件参数类型、传导 `chain` 至少 2 项且 `logic` 非空、宏观方向有仓位上限。
- gate 按 `signal → requires → condition.kind` 求值；`Transmission` 仅结构校验，不在 gate 评分。
- **主体不是本体节点**：`subject={type,code}` 仅作事件标签与价格/报告归属；不做主体图谱或主体间关系。`stock` 代码规范化为 5 位数字（`2513.HK → 02513`），非法 `subject_code_invalid:stock`；非 stock 类型 `code` 必须为原文可核验代码/固定简称，禁止空串；非法类型试作拒绝，不静默改成 `index`。主体间约束仅在未来某 gate 明确需要时窄化增加。

### 3.3 规则资产

当前 `rules/experience_rules.yaml` 为全局规则 + 预注册切片：

```yaml
version: 2
prompt: {observed: "...", false_positive: "...", check: "..."}
examples:
  positive: [hkflow-001]
  negative: [grade-b-directional, macro-veto-bullish]
experience:
  status: unverified
  sample_window: [2026-03-31, 2026-05-31]
  sample_count: 0
  source: "飞轮统计待积累"
  metric_spec: "A/F/R 与配对 bootstrap ΔQ（见 eval/gate.yaml）"
slices:
  - id: hkflow_pause_a
    signal: hk_stock_connect_inflow
    when: {macro_direction: [pause], source_grade: [A]}
```

- 加载期硬校验：`prompt`、正负例、`experience` 四要素、`slices` 唯一 ID/合法轴/信号存在；当前四切片：`hkflow_pause_a`、`hkflow_cut_a`、`buyback_a`、`policy_cut_a`。
- `experience` 是经验包络占位，不是 LLM 硬规则；当前 `status=unverified`，直到真实标签/飞轮样本积累。将来规则级经验先影响提示词/排序，稳定且验证通过后才可能窄化为确定性 `Condition`。

### 3.4 事件 JSON 契约

```jsonc
{
  "event_id": "hk_stock_connect_inflow|00700|2026-06-13|cls-12345",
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
    "quote": "8.5亿港元", "parsed_value": 850000000, "parser": "amount_regex_v1"
  }],
  "judgment": {
    "direction": "看多 | 看空 | 观望 | 待验证", "position_cap": 0.3,
    "macro_direction": "pause", "horizon": 10, "abstain_reason": null,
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

- 格式层：schema、类型/范围、别名唯一、主体严格校验。
- 事件抽取/报告摄取在事件生成时冻结 `asset_version`、`rule_id`、`effective_date_required`；`rule_id` 先按 `alias_index` 规范化信号再匹配预注册切片，未匹配落 `signal:<name>` 父规则。
- 标签落账时把决策上下文复制为 `DecisionContext`（`rule_id/asset_version/source_grade/macro_direction/position_cap/direction/abstain/effective_date_required/present`），T+10 不得按新版本回算。
- `outcome` 不进事件 JSON，由账本按 `event_id` 关联。

### 3.5 快照与字段级证据

- 每条事件必须有冻结原文：`experience/snapshots/<id>/snapshot.txt` + `snapshot.meta.json`；meta 必填 `url/fetched_at/sha256/encoding/char_count`，可选 `tool/session_id`。
- `evidence` 带 `locator` 与 `snapshot_id`；gate 校验 `quote == snapshot[char_start:char_end]` 逐字相等，数值/日期由 parser 从 span 解析后与 `facts` 比对。
- 金额 parser 支持 `亿/万/億/萬/港元/港币/HKD/千分位/M/B/K`；日期支持 `- / .`、中文年月日；原文只有月-日（`12-22`/`12月22日`）时用 `date_month_day_v1` 按事件年份补全，gate 用 `facts.event_date` 年份复算。
- `field` 只允许 `event_date/effective_date/amount`；quote 不支持或不在快照中按字段拒绝；报告摄取只接受工具快照逐字引用，不采信报告正文转述；优先选包含全部 quote 的快照。
- 快照缺失/哈希/编码/字符数不一致记为 `snapshot_missing/unreadable`。
- `conflicts` 每条至少 2 个不同值且 `values` 与 `source_grades` 等长；最高等级唯一则按来源等级优先并要求 `facts.source_grade` 一致，最高等级并列则由代码降级为「待验证」并写 `abstain_reason`；gate 报 `unresolved_conflict/conflict_grade_mismatch`。
- `links` 必须是已存在且非自身的 accepted `event_id`；重复或空值 `invalid_links`，缺失 `link_not_found`，自指 `self_link`。
- 评测集即使由 LLM 起草，也必须满足 1–5，并由独立审查模型复核。

### 3.6 标签与可复算口径

`decision_validity` 与 `forecast_hit` 分离，禁止混用：

- `decision_validity(T)`：决策时点是否合规（gate 通过 + 字段齐备 + 宏观/来源/仓位满足），纯确定性，不需价格。
- `forecast_hit(T+H)`：固定口径方向是否命中，只更新经验权重，不回头改 `decision_validity`。
- 传导叙事正确性不进入自动指标，只检查字段存在性。

固定口径（`gate.yaml` 冻结）：

| 项 | 定义 |
|---|---|
| 决策时点 `T` / 入场 | 事件 `as_of` 所在交易日，T 收盘后产出；T+1 开盘入场，停牌顺延并记录 |
| 出场 / 复权 | T+`H=10` 交易日收盘；yfinance 复权开/收盘；因子缺失 → `invalid` |
| 基准 | 默认 `^HSI`；港股通/科技按 `benchmark_by_signal` 取 `^HSTECH` |
| 超额 | `excess = (exit/entry − 1) − (bench_exit/bench_entry − 1)` |
| 命中 / 逆行 | 看多 `excess ≥ +2%`、看空 `≤ −2%`；看多 `≤ −8%`、看空 `≥ +8%` |
| 有效期 / invalid | 仅 `T+1..T+H`；窗口无可交易价、复权因子缺失、基准/行情重试仍缺失为 `invalid`；单日停牌顺延不算 invalid |

### 3.7 评测切分与审计

- **永久审计归属**：`audit_event_ids`（夹具固定 4 条）或实时 `sha256(audit_salt|event_id)` 落入 `audit_ratio` 分桶（默认 0.2）的事件永久为 audit；不随日期过期、不参与训练/验证/晋升，只报告。
- **滚动前向窗**：以最新非审计样本 `as_of` 为验证窗终点，`validation_days` 为窗长，`boundary_clear_days` 为边界清除区；窗口配置/版本随晋升 job 固定。
- 最终审计集每次晋升做配对 bootstrap；连续 `audit_degradation_runs=3` 次退化（下界 < 0）写 `frozen.json`，历史写 `audit_history.json`（保留最近 10 条）。

## 4. 裁决、指标与闭环

### 4.1 三分样本与统一分母

候选互斥三分，不得事后重分类：

- `valid`：有方向且标签可计算。
- `abstain`：观望/待验证且带理由；不进 A/F/R 分母，只进弃权率。
- `invalid`：有方向但标签不可计算；保留，与 `valid` 构成统一方向分母 `D = valid + invalid`。

`invalid` 不得改善分数：`hit` 记 0、`adverse` 记 1、`excess_for_score` 取 `-2%`；有效样本 `excess` 截断 ±20%。

### 4.2 指标与一致率

- `C = valid / candidates`；`E = (valid+abstain+invalid)/candidates`（必须=1）；`B = abstain / |D|+abstain`。
- `A = Σhit / |D|`，`F = Σadverse / |D|`，`R = Σexcess_for_score / |D|`；`M` 为 `signal × source_grade` 与基线的总变差漂移。
- `S`：固定 3 模型（`hy4-flash` / `deepseek-v4.1-flash` / `hy4`）× 固定夹具 ID（`consistency_fixture_ids` 4 条）× 固定字段（含 `abstain_reason/links/conflicts`）完全一致比例；`rationale` 只要求非空且 ≥20 字。
- `Q = 0.25·A + 0.25·norm(R) + 0.30·S − 0.20·F`；Q 仅可观测/必要条件，不替代门禁。

### 4.3 Gate 与晋升

**Gate 硬条件**：schema/版本/别名/夹具；快照 span 逐字与 parser 值；重放确定性；逻辑与冲突/链接；防作弊 `E=1、C≥0.50 且不低于基线−0.05、B≤0.40、M≤0.10、invalid≤0.10、A/F/R 同分母`；提升维 `ΔQ` bootstrap 下界 >0、`ΔF` 上界 ≤0；提案模型与审查模型不同；质量分/LLM 自评只进看板。

**晋升裁决（`run_promotion`）**：独立审查通过且未冻结 → 候选资产可加载 → 缺口事件过候选 gate → 负例仍被拒 → fixture 全匹配（fixture 模式） → `ΔQ` bootstrap 下界 >0、`ΔF` 上界 ≤0 → 硬门槛/无效样本/一致性 → 通过才写版本并切换 current。

**缺口闭环**：
- gate 正常策略拒绝（宏观/来源/仓位/生效日/冲突/链接等）直接 `status=rejected` 入池；`unknown_signal` → `alias_unmapped`，`unmapped` → `field_unmapped` 保持 `open`。
- schema 错误（含主体类型/代码）不进缺口池，进 `run_metrics` 错误码。
- `label_pending --auto-promote` 对新标签开放缺口生成 job；成功 → `resolved + resolved_version`；失败累计 `attempts/last_error`，2 次 → `rejected`；对仍 open 的已有 job 下一轮重试。`promotion_error` 仅作 rejected 观测记录。无 job 的 `alias_unmapped` 目前仍 open（已知例外）。

### 4.4 运行观测

- `run_metrics.jsonl`：按 `stage`（`extract/report-ingest/label-pending`）+ `run_id` 幂等写候选/接受/拒绝/打标/缺口/晋升/错误码。
- `manifest.json`：最近 run 资产、模型、快照、事件摘要；`replay` 用冻结快照重放 gate。
- `stats.json`：信号级与规则切片 `observing` 统计（含向父信号收缩，`status=observation`，不参与晋升）。
- `S`：`consistency-run` 按冻结夹具 ID 跑三模型；`label-pending --auto-promote` 仅在存在待裁决 job 且未显式给 S 时触发，失败按 0 fail-closed；否则读取已有 `experience/consistency.json`，缺失为 0。
- `dashboard` 只读展示晋升指标（审计集排除）、审计集报告、规则切片、gate 日志、缺口池、运行验收、版本状态；`acceptance` 汇总最近 3 次。

## 5. 运行与集成

- **run_goal.py**：从 `assets/ontology/current` 投影规则/本体到 system prompt（记录 digest）；生成 alphaN 报告并落工具快照。
- **CLI 主入口**：`report-ingest`（主通道）、`extract`（补充）、`label-pending [--auto-promote]`、`consistency-run`、`eval-fixtures`、`replay`、`rollback`、`dashboard`、`acceptance`、`flywheel`。
- **CI**：`.github/workflows/daily-intelligence.yml` 拆 `scrape-and-send` 与 `experience-flywheel`；`workflow_dispatch` 支持 `mode=all/scrape/flywheel`；工具快照用 artifact 跨 job 传递；每日 Action 在 `label-pending --auto-promote` 前按需生成 S；`HARNESS_LLM_MAX_TOKENS`（默认 16384）与 `--max-context-resets 2` 防止截断导致空报告。
- 模型/端点来自环境变量与 GitHub Secrets；审查者身份由环境强制注入，模型自称不采信。

## 6. 现状与验证（截至 2026-12-22）

### 6.1 已实现并验证

- 核心实现：事件契约、额度 gate、11 信号/关系/Transmission、冲突裁决、引用闭合、永久审计分桶、滚动前向、`DecisionContext`、4 个规则切片 observing、版本目录/回退、manifest/replay、缺口状态机与自动晋升、按需三模型 S、看板/验收。
- 本地：`pytest packages/scraper/tests -q` **93/93**、相关 ruff 通过。
- CI：`workflow_dispatch` 运行 `51075656373` **success**；最近一次运行 `extract` 接受 4/5、`report-ingest` 接受 6/12，已落 6 个报告事件；`label-pending` 扫描 10 个新事件待 T+10；无诊断日志。
- 已修复的真实问题：工具快照 `tool/session_id` meta 兼容（`snapshot_unreadable`）、月-日证据 `date_month_day_v1`、主体代码规范化、金额 `M/B/K` 与千分位、`ValidationError` 可观测详情、SDK 截断响应仍执行 `tool_calls`；阻塞抓取改为 daemon 线程 + 显式超时，避免挂起请求在 `asyncio.run` 退出时阻塞进程（曾导致 Action 6 小时被取消）。

### 6.2 当前数据状态与残余风险

- 真实 T+10 标签尚未产生（最新 10 个事件等标签），`stats.json` / 规则切片仍为空；fixture 晋升的 `ΔQ` 仍基于固定夹具，真实标签尚未接入晋升 ΔQ。
- 样本门槛：信号级 `verified` 与将来规则级均需 **≥30 `valid`**（当前真实样本 0）；低频信号只观察，禁止降门槛。
- 规则级经验只有观测/占位：`experience.status=unverified`，`rule_id` 目前只用于归因；无真实数据前不自动改阈值或硬约束。
- 已知例外：无候选的 `alias_unmapped` 缺口仍保持 open；`field_unmapped` 依赖后续标签/任务；schema 错误只进运行指标不入池。
- 运维缺口：流式实时看板未做；真实长周期统计功效待验证；Action 抓取步骤已加外层/步骤超时，避免无限挂起。
- 复杂主体关系/知识图谱明确不做；仅当 gate 有具体需要时才加窄关系。

## 7. 演进路线：信号级经验 → 规则级经验

**目标定义**：规则级经验是按预注册决策上下文切片得到的经验包络（`rule_id` 的样本区间、A/F/R、区间、衰减权重），不是 LLM 生成的一堆 `if` 硬规则；方向仍由 LLM 提出，统计不直接改写硬约束。

**现在只做基础（已完成/持续）**：
- CI 实跑验收与有效样本产出率观察；当前瓶颈从解析/快照转向真实 T+10 标签积累。
- 事件 provenance 与 `DecisionContext` 冻结，规则切片 pre-register（2–4 个），统计只 observing/向父信号收缩。
- fixture 回归与真实经验隔离，真实标签先观察、不接晋升。

**真实样本达标后再做**：
1. 规则级统计验证：单 `rule_id` ≥30 `valid`，滚动前向、衰减、分层收缩、配对 bootstrap；审计集只报告。
2. 双门槛晋升：fixture golden/负例不退化 **且** 真实滚动验证 `ΔQ` 下界 >0、`ΔF` 上界 ≤0，再叠加覆盖率/无效样本/一致性/未冻结门槛。
3. 规则经验落盘：达到门槛后写规则 `experience` 包络；先影响提示词/排序，稳定后再窄化为确定性 `Condition`（代码执行）。
4. 失效条件/期限演进：单信号与切片均有足够样本、且不同期限切片通过前向验证后，再评估调整 `adverse_move / horizon`；当前固定 10 交易日、-8% 不变。
5. 主体关系：仅当 gate 需要时增加窄关系（如个股→板块/指数）；不新建图谱。
6. 更细 `S`：切片样本充足后再评估规则级一致性；当前保持全局固定模型/夹具。

**明确不做**：自动规则挖掘/决策树、按小样本切规则、LLM 直接把统计改写成硬 gate、用新版本回算历史伪造规则经验、队列/数据库/常驻服务、每日全量三模型、主体图谱。

**升级验收**：账本每个新标签有不可变 `DecisionContext + rule_id`；规则切片展示 `observing` 且不影响当前 gate；切片达标晋升后 fixture/真实前向 ΔQ/审计/版本切换均有留痕；下一次运行确实读新版本且 manifest 可见。

## 8. 技术规范符合性自检

### 8.1 安全设计（`convention/02-安全规约-设计.md`）

| 维度 | 结论 | 说明 |
|---|---|---|
| 凭证与密钥 | 满足 | 密钥来自环境变量/GitHub Secrets；日志/JSON 不落密钥 |
| 输入校验与防注入 | **部分满足** | schema/类型/白名单/快照逐字校验；**风险**：新闻文本含提示词注入；**缓解**：LLM 仅提案，写资产需 code gate，URL 走既有工具校验 |
| 最小权限 | 满足 | 写资产/版本指针受 gate 保护；审查者身份环境强制 |
| 依赖安全 | 满足 | 不新增运行时依赖；复用 AkShare/yfinance/aiohttp，版本锁在 lockfile |
| 输出编码 | 满足 | JSON 序列化落盘；one-pager 渲染转义 |
| 密码学 | 满足 | 无密码学需求；SHA-256 仅用于变更检测/内容寻址 |

### 8.2 日志与可观测性（`convention/03-日志与可观测性.md`）

| 维度 | 结论 | 说明 |
|---|---|---|
| 不打敏感信息 | 满足 | 记录 `run_id/event_id`/判定/快照 hash，不记正文、Key、PII |
| 结构化与级别 | 满足 | gate 事件 JSONL；`run_metrics/manifest` 结构化；`S`/验收/看板可查询 |
| 适量 | 满足 | 只在 gate 判定、缺口、审查、晋升点写事件，不逐 token |

### 8.3 并发·资源·幂等（`convention/04-并发·资源·幂等.md`）

| 维度 | 结论 | 说明 |
|---|---|---|
| 资源释放 | 满足 | 文件上下文管理；版本/JSONL 原子替换 |
| 避免竞态 | **部分满足** | 单机定时 CLI 为主，版本切换用原子符号链接；**风险**：多写者手工改 YAML 可能丢更新；**缓解**：版本目录写入/回退，避免手工绕过 |
| 写操作幂等 | 满足 | `event_id/patch_id/gap_id` 派生；重复消费一致；`current` 同版本为空操作 |
| 重试退避 | **部分满足** | LLM/价格/抓取已有重试与上限；阻塞抓取使用 daemon 线程 + 超时，挂起线程不再阻塞进程退出 |

## 9. A–H 防翻车清单映射

| 项 | 本设计对应 | 缺口/边界 |
|---|---|---|
| A 数据主权 | 价格/标签代码复算，字段回指快照 span；LLM 仅提案 | 方向由 LLM 提出，靠双锚/覆盖率/gate 兜底 |
| B 边界与权限 | 工具白名单、资产 schema、gate 保护版本指针 | 提案/审查工具集显式收窄 |
| C 校验过滤 | 格式/事实/逻辑/防作弊 gate 代码裁决 | 规则语义正确性靠负例、独立审查、审计集 |
| D 交付对账 | 字段↔快照逐字/逐值对账；无来源进 unmapped | 转述类新闻溯源失败率偏高，按来源降级 |
| E 韧性 | 超时/重试上限/熔断/工具降级；daemon 阻塞调用不阻塞退出 | 流式实时看板待补 |
| F 可观测 | 看板 + 运行验收 + S/指标/缺口状态 | 实时流式看板未做 |
| G 人机协同 | 自动优先，版本+diff+manifest 留痕，审计冻结 | 自动合入靠 gate/rollback；禁止绕过 gate 手工改 |
| H 多 Agent | 单 Agent SDK；提案/审查是同一 Agent 不同 run | 非目标：多 Agent 治理 |

## 10. 决策记录

| 议题 | 结论 |
|---|---|
| 优化目标 | 短期方向预测可校准；`decision_validity` 与 `forecast_hit` 分离；传导叙事不自动评分 |
| 本体形态 | 经验链（信号/条件/传导/失效/结果），不是实体字典或报告模板 |
| 主体边界 | 主体只作事件标签 `{type,code}`，严格校验并规范化 stock；不做主体图谱 |
| 经验层级 | 事件契约是永久主干；经验粒度从信号级→规则级，不是替换（§1.1） |
| 代码化范围 | 来源/证据/数值/仓位/字段完备性/裁决/版本由代码；方向留 LLM 但结构化 |
| 一致性口径 | 固定模型×固定夹具 ID×固定字段集，`S ≥ 0.85`；`rationale` 可不同 |
| 模型来源 | 环境 `HARNESS_LLM_MODEL/REVIEWER_MODEL` 优先，回退 `gate.yaml`；CI 用 Secrets |
| 评测集 | 固定夹具 + 独立审查；永久审计集（显式 ID + 哈希分桶）永不参与晋升 |
| 样本门槛 | ≥30 `valid`；统一 `D=valid+invalid`；bootstrap 下界判定提升 |
| legacy | 只提供先验，严格样本隔离账本，不进 golden/晋升回归 |
| 晋升/回退 | gate 通过写版本目录并切换 `current`；回退指回旧版本；不做旧格式兼容 |
| 提交 | `type(scope): 简述 [AI]` |

## 11. 演进摘要

| 阶段 | 结果 |
|---|---|
| P0–P2 | 事件契约/快照/三维 gate/标签/指标/bootstrap/缺口捕获/独立审查/版本目录 |
| CI 与报告资产化 | `run_goal` + 工具快照 artifact + `report-ingest` 隔离账本 + 技能 SOP 化 |
| Phase 0–4 | 默认暂停自动晋升→审计口径/夹具/抽取韧性/manifest/replay/rollback/运行验收 |
| 设计收口与基础 | Transmission/冲突裁决/引用闭合/三次审计冻结；永久哈希审计、决策上下文、规则切片 observing |
| 2026-12-22 实战修复 | 工具快照 meta、月-日证据、主体代码规范化、金额解析、schema 错误定位、SDK 截断工具调用 |
