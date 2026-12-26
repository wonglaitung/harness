# Future AGI — 把「自改进」做成生产流量的固定回路（Epoch 门控）

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | 首次把「Agent 自改进」落成**有客观门控的工程装置**：Trace（真实流量）→ Evaluate（判因）→ Simulate（用模拟用户重放失败）→ **Epoch（把每个修复当作完整运行来试跑，只保留赢家；破坏了原本通过用例的修复被直接拒绝；无效修复被丢弃）** → Ship/Gateway 护栏 → 新流量再入回路。「改进必须是一次完整运行的回归差分」是核心新原语 |
| 采用广度 | ☆☆/5 | Apache 2.0 自托管，SDK 覆盖 Python / TS / Java / Go / C#，OpenTelemetry 原生；50+ 框架的现成 instrumentation；未见第三方在其上构建新范式 |
| 时间新鲜 | ☆☆☆☆☆/5 | GitHub trending 2026-12-25 捕获，单日 +1180 stars |
| 社区热度 | ☆☆☆/5 | 单日 1180 stars；Docker Hub / PyPI / npm 分发存在，尚未见 HN 高分讨论 |
| **总体判断** | ✅ | **新范式（早期，热度侧已验证，采用广度待观察）** |

## 技术定义 (What)
Future AGI 是围绕 Agent 的「自改进基础设施」：用 OpenTelemetry 记录每一次真实运行；对 trace 自动打分（regex / code / LLM / agent-as-judge）；用模拟用户 + 测试世界重放失败；然后用 **Epoch** 机制——把每个候选修复当成一次完整运行去跑、按回归差分选赢家——决定是否上线；上线由 Gateway + guardrails 兜住，新流量再喂回回路。

## 行业痛点 (Why)
评测（eval）已经是标配，但**评测结论不会自动变成生产改动**：模型不知道上周哪条回答错了、不能上线前先试、也不能判断修复有没有打坏别的东西。市面上的可观测/eval 平台终点是「看板」，不是「改完还能证明没坏」。

## 旧范式 vs 新范式
- **旧做法**：可观测只看日志；A/B 测试靠长期线上分流；提示词优化靠人工读 trace 然后手改；「自改进」停留在论文里的单轮自我批判。
- **新做法**：一个闭回路的工程装置——失败 trace → 模拟重放 → **完整运行级 Epoch 门控（回归门禁）** → Gateway 上线 → 新 trace 再入。改进提案必须能被**回放证明**，而不是被相信。

## 生产力影响 (How)
把「评估 → 改进」之间的人工搬运工去掉。对齐了业界正在形成的两个判断：**评测的价值在于能改变行为**，以及**自改进必须带回归门禁**（否则越改越坏）。零代码接入路径（`fi-instrument python app.py`）显著降低试用门槛。

## 采用成本
自托管：约 800 MB 镜像，2 vCPU / 4 GB RAM，首次启动 10–20 分钟；Cloud 免费层可先用。SDK 一行接入（`fi-instrument python app.py` 或 `fi_instrumentation.init()`）。

## 采用案例
- 内置 **Jev**（类型化决策模型）用于 instant eval：如「助手是否解决了请求？」——无需先建 eval 就能问，属同一波「决策模型」范式。
- Error Feed / Insights：自动把失败 trace 聚成 issue 并给原因与修复建议（生产级自改进的第一跳）。

## 风险/局限
- 功能面极宽（Trace / Eval / Simulate / Improve / Gateway / Prompt 优化全塞一起），存在「平台臃肿、每个模块都不够深」风险。
- Epoch 的「完整运行」成本随 Agent 步数线性上升；模拟用户的保真度成为新瓶颈（模拟没复现真实失败，则改进无效）。
- 单日 star 爆发可能含营销成分；需观察 3 个月后的 issue/PR 活跃度。

## 核心线索
- GitHub：https://github.com/future-agi/future-agi
- 文档：https://docs.futureagi.com
- 发布时间：2026-12-25（trending 捕获，单日 +1180 stars）
- 当前状态：活跃（Apache 2.0，自托管可用）
