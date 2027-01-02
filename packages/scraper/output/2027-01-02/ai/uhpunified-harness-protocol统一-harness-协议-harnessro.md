# UHP（Unified Harness Protocol，统一 Harness 协议）+ HarnessRouter — 交换单位从「补全」变成「任务」

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆☆/5 | 明确定义了一条独立协议层：**「交换单位是任务（job），不是补全（completion）」**；把 skills、tools、models、context、permissions、environments、sessions、files、artifacts 统一到同一份契约；给出 OpenAPI 3.1 + JSON Schema 2020-12 机器可读规格与可运行的一致性测试套件 |
| 采用广度 | ☆☆☆☆☆/5 | 单仓库支撑 **38 个 harness 底座**（Codex、Claude Code、Hermes、Gemini CLI、Cline、Aider、OpenHands 等）；Apache-2.0 开放实现与扩展；公开归属的 harness 使用排行榜 |
| 时间新鲜 | ☆☆☆☆/5 | 规格版本 `2026-10-19`，Draft standard 状态；Community Edition 开源在当期窗口内进入 GitHub trending（TypeScript 类） |
| 社区热度 | ☆☆☆☆/5 | GitHub **4.9k stars**（站点自述并经 GitHub 徽章交叉），当期 trending 45 stars/day |
| **总体判断** | ✅ | **新范式** |

## 技术定义 (What)

UHP 是一个跑在「应用」与「完整 Agent harness」之间的开放 HTTP 契约。harness 被定义为**完整 Agent 运行时**（自己规划、调工具、改文件、回报结果），UHP 则标准化产品「驱动」它所需的全部动作：启动任务、跟进进度、延续对话、取消、取回产出文件、理解失败原因。

## 行业痛点 (Why)

Codex、Claude Code、Hermes 各自都会干活，但没有任何两个在「产品该怎么驱动我」上达成一致。结果是**每个产品为每个 harness 重答一遍同样的问题**。项目自陈：4 个 harness 对应 36 项集成责任，加到第 5 个升至 45 项；接入 HarnessRouter 后产品侧始终只有 1 份集成。

## 旧范式 vs 新范式

- **旧做法**：模型 API（消息进、token 出、工具自己跑）+ 每个产品为每个 harness 手写适配层。
- **新做法**：模型 API 给的是**一个回合**，UHP 给的是**一个任务**——活交进来，拿回一个跑着的 Agent，它用自己的一套工具、守自己的会话、交回结果与文件。附带的 HarnessRouter 用同一套 API 调度 38 个底座，并给出跨 harness 成本/延迟对照（同任务下成本从 223 credits 降至 0.47、端到端延迟 4m36s → 1m25s，最低成本与最快配置因任务而异）。

## 生产力影响 (How)

产品团队不再为「下一家 harness 上线」排工程期；harness 变得**可插拔、可互换、可跨应用复用**。同时「换 harness 优化成本/延迟」第一次变成一种常规运维动作，而非重写集成。

## 采用成本

自托管需 Docker、约 12 GB 磁盘、自己的 provider API key；无托管依赖（不需要账号、许可证密钥或回连）。协议层为 Apache-2.0，可自由实现扩展。

## 采用案例

- HarnessRouter 自述支持 38 个 harness 底座（Codex / Claude Code / Hermes / Pi / DeepSeek Harness / OpenCode / Gemini CLI / Cline / Aider / OpenHands / Mistral Vibe 等），并有支持矩阵标明每个在哪些 provider 上可跑。
- Care Prep Benchmark：同一任务跨 Codex、Claude Code、Hermes 配置对照。
- 生态定位页把 UHP 与 MCP（模型上下文协议）、A2A、ACP、AG-UI 并列比较。

## 风险/局限

- 规格为 Draft standard，版本号本身声明「会变」，长期兼容性待观察。
- 「38 个底座」为项目自述的支持矩阵，第三方独立复现未验证。
- 成本/延迟对照的「最优配置因任务而异」意味着基准不可当作通用结论。

## 核心线索

- GitHub：https://github.com/HarnessRouter/harnessrouter
- 协议规格：https://unifiedharnessprotocol.org/
- 首发来源：UHP 官方规格页 + GitHub Trending（TypeScript）
- 发布时间：规格版 `2026-10-19`
- 当前状态：活跃 / Draft standard

## 趋势归属

- 智能体运行时、沙箱与 Harness：harness 被正式定义为「完整 Agent 运行时」并升格为可共享基础设施与可插拔底座
- 协议、技能与能力生态：以 OpenAPI + JSON Schema 形式给出独立协议层，与模型上下文协议、Agent 间协议并列定位
