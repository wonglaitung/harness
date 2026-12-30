---
name: hk-stocks-alpha
description: 港股 Alpha 事件捕获，捕捉政策驱动、资金流向、投行评级等信号
tools:
  allowed:
    - fetch_hkex
    - fetch_financial_news
    - fetch_url
    - save_one_pager
    - read_history_report
governance:
  agent_id: hk-stocks-alpha
  version: 0.1.0
  approved_by: "wonglaitung (local activation 2026-11-27)"
  business_intent: 捕捉港股 alpha 事件（政策、资金流、投行评级、衍生品）并输出可追溯研究报告；只做研究，不执行交易。
  owners:
    accountable: "wonglaitung (repo owner)"
    technical: "wonglaitung (repo maintainer)"
  material: true
  tools:
    - name: fetch_hkex
      capability: read
      idempotent: true
    - name: fetch_financial_news
      capability: read
      idempotent: true
    - name: fetch_url
      capability: read
      idempotent: true
    - name: save_one_pager
      capability: write
      idempotent: false
    - name: read_history_report
      capability: read
      idempotent: true
  workflow:
    shared_tools: [read_history_report]
    steps:
      - id: collect
        tools: [fetch_hkex, fetch_financial_news, fetch_url]
        complete: any
      - id: publish
        tools: [save_one_pager]
        timeout-minutes: 5
  limits:
    max_tool_calls_per_run: 50
    max_calls_per_minute: 20
    max_tokens_per_run: 200000
    approval_timeout_seconds: 300
    signal_thresholds:
      consecutive_denials: 5
      consecutive_failures: 3
      step_violations: 3
      step_reentry: 5
      out_of_scope_attempts: 3
      guard_unresolved: 3
      approval_timeout: 3
      branch_overlap: 1
  intervention:
    kill_switch: file
    fallback: manual_report
---

# 港股 Alpha 事件捕获技能

## 0. 资产优先

本文件是**人读工作流 SOP**；判断标准以可版本化资产为准：

- `../assets/ontology/current/ontology.yaml`：11 类信号、别名、生效日要求、宏观仓位上限。
- `../assets/ontology/current/rules.yaml`：宏观否决、来源等级、可执行性、冲突处理、正负例。
- `../assets/ontology/current/gate.yaml`：标签口径、指标权重、样本门槛、双模型。

`run_goal.py` 会把上述资产的紧凑投影注入 system prompt。若本文与资产冲突，**以资产为准**；不得凭记忆重写阈值或信号列表。

## 1. 目标与边界

- 捕捉政策驱动、资金流向、投行评级、衍生品异动等事件，输出可追溯研究报告。
- 只做研究，不执行交易，不给出下单指令。
- 每条信号必须有原文证据、来源等级、数据截止时间与失效条件；无证据即降级为待验证或丢弃。
- 港股多源共振：南向资金、外资/投行评级、衍生品重货区需分别核查，不可互相替代。

## 2. 工具工作流（按 frontmatter steps 执行）

1. **collect**：按需调用 `fetch_hkex`（异动/行情）、`fetch_financial_news`（快讯/宏观）、`fetch_url`（原文深挖）。任一工具连续失败 2 次即停止重试，改用其他来源并在报告标注「工具降级」。
2. **关联检查**：连续多日、趋势验证、对比分析类信号必须调用 `read_history_report`；找不到历史就标注「首次记录」并建立基线，不中断工作流。
3. **publish**：用 `save_one_pager` 的 Simple 模式（`title` + `content`，`domain="stocks"`）保存报告。

## 3. 判定流程（资产驱动）

1. **宏观否决层先行**：按资产里的宏观三态与仓位上限判定。命中否决时只给「不宜重仓 + 仓位上限」，不得输出左侧看多。
2. **信号归类**：只使用本体中的信号 ID 与别名。出现新说法时写入 `unmapped`，不得自行发明信号类型；别名冲突按资产加载错误处置。
3. **可执行性闸门**：事件主体、发生日（事件型需生效日）、可量化数值、A 级官方来源四项缺一即降级为「待验证、0 仓位、不计数」；B/C 级来源必须标注「未经原始数据交叉验证」，不得给出可执行结论。
4. **证据纪律**：数值必须来自可逐字定位的原文 span；来源冲突时按来源等级优先并记录，同级冲突降级为待验证。
5. **前后一致性**：若与前次判断相反，必须在「历史关联分析」说明证伪点与分子端逻辑是否已撤回；价格反向只标后续演进，不追认为当时正确。

## 4. 输出规范

- 分三类输出：合格左侧机会 / 右侧共振 / 待验证（含只有果没有因的信号）。
- 数量目标是上限不是下限；未达标必须写明原因，禁止降低标准凑数。
- 每个信号必须带：类型与可执行性、来源等级（A/B/C）、数据截止时间、失效条件。
- 宏观否决命中时，报告不得出现「左侧看多」，只给观望与仓位上限。
- 禁止交易窗口内只输出观望，不写操作建议。
- **术语可读性**：英文缩写首次出现必须写中文全称与缩写，例如 HSI（恒生指数）、HSTECH（恒生科技指数）、IPO（首次公开募股）、ETF（交易型开放式指数基金）、AH 股（A股与H股）、PE（市盈率）、PB（市净率）、BP（基点，1bp=0.01%）；`10Y/2Y` 写成 `10年期/2年期美债收益率`，`pct` 写成 `百分点`，`M/B` 写明 `百万港元/十亿港元`，不得只写裸缩写；正文、标题与表格中的信号类型一律写中文名（如板块全线共振、港股通大额流入），不得输出 ontology 英文 ID/内部 ID。

## 5. 交易快报骨架

```markdown
# {股票名称} ({股票代码})

## 事件概要
- 事件 / 时间 / 信号类型 / 可执行性 / 来源等级 / 数据截止时间

## 宏观否决层
- 方向判定 / 仓位上限 / 纪律声明

## 历史关联分析
- 相关历史信号（日期 + 判断 + 演进路径）
- 有历史：判断调整与证伪点；无历史：标注首次记录并建立基线

## 信息来源
- 主要来源（名称 + URL + 等级）
- 辅助验证（公告 / 资金流 / 评级）
- 数据时效与下次更新

## 信号优先级
- 确定性 / 时效性 / 赚钱概率（评分口径见资产，不在本文重述）
- 总体判断：✅ / ⚠️ / ❌

## 市场信号解读
- 基本面影响（量化优先）
- 资金面共振（南向 / 外资）
- 宏观环境配合

## 反面视角
- 至少两条风险或反证，必须包含失效条件

## 交易策略
- 方向判断 / 入场条件 / 仓位管理 / 止损位
- 宏观否决或禁止交易窗口时本节只写观望与仓位上限

## 数据跟踪清单
- 后续需跟踪的字段、频率与来源
```

## 6. 纪律与降级

- **宁缺毋滥**：宁可漏掉也不误报；99% 的新闻是噪音。
- **区分左右侧**：左侧是机会，右侧是确认；板块共振只作广度信号，不据此选个股。
- **时效性**：关注首次出现时间；持续性背景变量不满足「首次出现」标准。
- **工具降级**：同一数据工具连续失败 2 次后不得再调用；改用媒体源并标注未完成交叉验证。
- **非关注池**：关注池外的标的只作背景，不作为合格左侧机会计数。
- **不做追认**：价格反向超过阈值时按资产流程复盘，不改写当时判断。
