# CLI Agent Orchestrator (CAO) — Process-Fidelity Orchestration（进程保真编排）

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | 明确拒绝「用 SDK 重写 Agent」，把「Agent 保持为完整原生 CLI 进程」立为编排层的第一性前提：每个 worker 是独立 tmux 会话里的真实进程，保留原生认证与全部能力；编排层只做派发/权限/记忆/可观测。配套两项副产物：ephemeral single-use helper agents（Agent 自建一次性助手）、launch decisions 由**本地决策模型**（JevK5-4B，回环 `/v1/systemone`）出路由且只留 content-free 记录 |
| 采用广度 | ☆☆/5 | 已适配 13 家 provider CLI（Claude Code / Codex / Kiro / Antigravity / Hermes / Kimi / Qwen Code / MiniMax Code / Copilot / OpenCode / OMP / Cursor / Grok Build）；有 MCP Apps、Web UI、Kubernetes(EKS) 部署示例，但尚无第三方项目引用 |
| 时间新鲜 | ☆☆☆☆/5 | awslabs 新项目，GitHub trending 当日仅 12 stars today（新但未爆发），PyPI 有 tag 化发布 |
| 社区热度 | ☆☆/5 | 未进 HN 热榜，stars 体量小；社区共鸣集中在文档与课程，而非讨论 |
| **总体判断** | ⚠️→✅ | **观察中偏正面**：概念维度扎实（2 项硬指标：概念创新 + 时间新鲜），但社区验证不足，尚不能视为已被采纳的新范式 |

## 技术定义 (What)

CAO 是一个本地 `cao-server` + 客户端工具：它在独立的 **tmux 会话**里启动各家编码 CLI 的**真实进程**，并给一个 supervisor（如内置 `code_supervisor` 档案）提供派发、并发、停止、附加观察的工具。被编排的 Agent 不是被「模拟」的，它们保留自己的登录态、工具、系统提示与原生行为——编排层与 Agent 之间是**进程边界而非 SDK 边界**。

## 行业痛点 (Why)

多 Agent 编排的现有两条路都失真：

1. **重写路线**：用某个框架的 agent loop 接管一切 → 原生 CLI 的能力（登录态、内置工具、权限模型、上下文管理）全部丢失，且永远落后于原厂更新；
2. **单进程多角色路线**：一个进程里塞多个 prompt 人格 → 没有真正的隔离、并发、崩溃边界，观测困难。

而真实工程里开发者是**混用** harness 的（Claude Code 改代码、Codex 跑批、Copilot 过 review），没有任何一家的编排能跨厂商。

## 旧范式 vs 新范式

- **旧做法**：为了「统一编排」，把 Agent 降级成 API 调用 + 自建工具循环；或干脆放弃编排，人工开多个终端贴任务。
- **新做法**：Agent 原样保留为进程，编排层只做**会话、派发、角色权限、跨会话记忆**四件事；「保真（fidelity）」优先于「统一（uniformity）」。路由决策亦下沉——用本地小决策模型（JevK5-4B）判「该派给谁/该不该启动」，且落盘不存内容，只存决策。

## 生产力影响 (How)

- 让「同一任务按 harness 特长分派」成为可编程动作，而不是人的判断；
- tmux 会话 = 天然可附加、可回看、可杀死的资源边界 → 长任务不会污染主终端；
- 角色化 tool allowlist 由 provider 侧强制 → 多 Agent 协作的权限面第一次可审计；
- 一次性 helper agent 让「子任务」有生命周期（创建即销毁），避免 Agent 池膨胀。

## 采用成本

中等。需要 Python ≥3.11 + tmux ≥3.3 + uv，且至少一个 provider CLI 事先完成认证；单机可用，团队规模需接 EKS 示例。学习成本主要在「supervisor 档案（agent profile）」的写法与工具限制配置。

## 采用案例

- **AI-DLC portfolio**（仓库示例）：跨多个仓库与隔离 worktree 并行推进多个 intent；
- **Hierarchical robot factory**（仓库示例）：1 supervisor + 3 team-manager 驱动 9 台 Open Duck Mini 走"制造-装配-出货"仿真线并做瓶颈平衡——展示的是「组织层级」而非「单体 Agent」的编排能力。

## 风险/局限

- 硬依赖 tmux：Windows 原生体验打折，容器内需 PTY 支持；
- 「进程保真」意味着一部分可观测性只能靠抓终端流（虽有 HTTP API + PTY WebSocket 契约）；
- Agent Plugins 通路面默认 gated off（待命名决策），生态扩展暂未开放；
- 12 stars today 级别的社区体量，长期维护承诺未经检验。

## 核心线索

- GitHub：https://github.com/awslabs/cli-agent-orchestrator
- 文档：https://awslabs.github.io/cli-agent-orchestrator/
- PyPI：https://pypi.org/project/cli-agent-orchestrator/
- 首发来源：GitHub Trending（Python, daily）
- 当前状态：活跃（新项目，功能面广于社区面）
