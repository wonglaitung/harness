# QM (YC) — Scoped Multiplayer Agent Harness（作用域即协作边界）

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ★★★★/5 | 明确把「个人助理形状的 Agent」立为要反对的旧范式，提出 scope（人 / 房间 / 项目）作为记忆、文件、钥匙串、权限、cron、沙箱的统一隔离单元；并把「共享房间不可读个人记忆」「姿态只能收紧不能放宽」「命令策略在 Dangerous 姿态下依然生效」写成硬约束，而非最佳实践 |
| 采用广度 | ★★/5 | 背后是 YC（yc-software 组织）+ 多家基础设施厂商接入（DigitalOcean Marketplace、E2B、Render、Superserve、Agent 37 托管版）；但核心项目自身生态仍早期 |
| 时间新鲜 | ★★★★/5 | 2026-12 仍在活跃开发，出现在 GitHub Trending TypeScript 榜单 |
| 社区热度 | ★★/5 | 未进 HN 高分榜，stars 当日未见爆发；属机构背书强于社区热度 |
| **总体判断** | ✅ | **新范式（早期）**：概念创新 + 时间新鲜两点满足；「团队级 scope 隔离」在同类 harness 中未见同构设计 |

## 技术定义 (What)

QM 是「多人版 Agent harness」。核心是一台无头（headless）服务：Fastify HTTP API + Postgres（会话 / 记忆 / 队列）+ Agent 循环（基于 Pi，可跑多家模型）。Agent 只暴露一小撮固定工具，其中 `execute` 会在该 scope 自己的持久沙箱里跑命令——装过的工具会留在沙箱里，下次还在。

Slack 与 Web 共用同一套身份与配置；Slack 是 core 进程内监督的插件。

## 行业痛点 (Why)

1. **个人助理形状不可扩展**：把单个 Agent 拉进团队群，记忆、权限、审计全部糊在一起。
2. **托管常驻 Agent 的数据主权问题**：Dots / Grok Bot 跑在别人的云和别人的模型上。
3. **安全姿态与协作需求冲突**：要么全员共享一切，要么只能单机自用。

## 旧范式 vs 新范式

- **旧做法**：一个 Agent、一份全局记忆、一个权限；团队共享 = 把 bot 拉进群。
- **新做法**：scope 是原语。每人 / 每房间 / 每项目各自拥有记忆、文件、钥匙串视图、权限、cron、Web 应用、持久沙箱；协作通过显式授权（Open / Isolated 共享姿态）而非隐式共享。姿态自上而下只能收紧。

## 生产力影响 (How)

- 「给团队 50 人上 Agent」变成可部署工程：`qm init . --org <slug> --target <aws|render|fly>` 生成组织自有部署仓库，然后用你自己的 coding agent 走完基础设施、登录、连接器凭证、部署与在线验证。
- 核心与本团队定制分层：核心来自 `@yc-software/qm` npm 版本，团队的 org config / 自定义工具与技能 / 沙箱镜像 / 基础设施全在 deployment directory 里，可独立演进。
- 后台劳动常驻：cron、watch、入站 webhook 在你不看的时候继续跑（帮团队追发票、定时整理收件箱、监控 CI）。

## 采用成本

- 需要 Node ≥ 24.15 与一个 Postgres（测试也要）。
- 需要接受「Agent 以操作者本人凭证行事」这一安全模型，并自行承担 SECURITY.md 里列出的限制。
- Strict 姿态可用性差（每次工具调用都要批），实践中需要先配命令策略。
- 贡献路径非主流：YC 明确「我们收人类写的文本，不收代码」——想要的功能写成 `adrs/` 下的 .md 提案。

## 采用案例

- **DigitalOcean Marketplace / Render / E2B / Superserve**：官方列出的四条自托管路径，说明「一键部署一个团队 Agent」已成既定配置项。
- **Agent 37**：第三方托管版，验证「QM 可作为产品底座」。
- 尚缺公开的大规模团队使用案例——这是它仍为「早期」而非「范式确立」的关键缺口。

## 风险/局限

- **社区验证不足**：没有 HN 级讨论，采用广度靠厂商集成而非开发者自发传播。
- **安全责任转移**：文档明言 Agent 用你的凭证与权限行事；企业落地需要额外审计与隔离投入。
- **依赖 Postgres 与固定工具面**：工具面「小而固定」是设计选择，但也意味着复杂工作流要靠 `execute` 逃逸，形态可能退化为「沙箱 + shell」。
- **贡献模型可能抑制生态**：不收代码 PR 的策略利于架构一致性，但会显著降低外部开发者参与意愿。

## 核心线索

- GitHub：https://github.com/yc-software/qm
- 文档：https://labs.ycombinator.com/qm/
- 首发来源：GitHub Trending TypeScript（weekly）
- 发布时间：2026 年（当前活跃，v 未固定）
- 当前状态：活跃开发中（早期）
