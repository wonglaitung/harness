# OpenComputer — Cloud-Agent Latency Parity

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆/5 | 明确提出「云 Agent ≠ 后台 Agent」是对等价性谬误的否证，并把「上下文切换 ≈ LLM token cache miss」作为延迟的经济学论证；但产品形态（Slack + 沙箱 + PR）本身不是首创 |
| 采用广度 | ☆☆/5 | 开源自托管，支持 Claude Code / Codex / OpenCode 三种 harness，覆盖 AWS/GCP/Azure；尚未见第三方集成 |
| 时间新鲜 | ☆☆☆☆/5 | 上线约 7 周（alpha 数月），2026-11 仍在快速迭代 |
| 社区热度 | ☆☆/5 | Show HN 118 points（低于 150 主榜阈值，属早期但有验证） |
| **总体判断** | ⚠️ | **观察中（强纲领，弱首创）** |

## 技术定义 (What)
开源的 Devin 替代：Slack 线程里 @Computer，它在自己的一台电脑上干活，团队可全程围观并中途纠偏，产出以 PR 形式落地。整栈开源到计算层——网关 Calvin 跑在单台仅出网的 VM 上，每线程一个 rootless Podman 会话，状态先落本地盘再持久化到 git-backed store，控制面在 Cloudflare Workers / Durable Objects。

## 行业痛点 (Why)
云 Agent 被默认为「后台任务」，于是失去了交互性。上下文切换成本被严重低估（作者类比 token cache miss），反馈延迟导致返工随速度非线性放大：等到 PR 出来才 review，可能 90% 要重做。

## 旧范式 vs 新范式
- **旧做法**：云 Agent = 后台 fire-and-forget。用 WIP 堆积换并行度，人退出回路。
- **新做法**：云 Agent 延迟压到本地级，人持续在回路里迭代需求，再放 swarm。本地与云不再是「交互 vs 批量」的分界。

## 生产力影响 (How)
- Slack → 首个 push 中位数：4 个 PR 全绿 **56s vs Devin 185s**（3.3x）；快于 4 个最流行云 Agent 均值 2.6x。
- 同任务直接对照本地 Claude Code：**32.0s（云）vs 36.2s（本机）**——云端反超本地，是这条范式最有力的单一数据点。
- 交付形态对齐现有工作流：结果就是 PR，不是聊天记录。

## 采用成本
云版 2 分钟；自托管支持 AWS/GCP/Azure，单 VM，需锁为仅出网。团队需接受 Slack 为主界面。

## 风险/局限
- 基准是自家博客、自家任务集、5 次中位数——选型需自行复现。
- 「快」的可持续性依赖模型供应商的 API 延迟与 Cloudflare 的 Durable Objects 配额，两端都不在自托管者手里。
- 交互性优先与「放 swarm」在同一篇里并存，边界（什么时候该并行、什么时候该聊）尚未给出可操作判据。
- 产品层同质化风险高：Devin、Replicas、Capy、Hoplite 都在同一格子里。

## 核心线索
- GitHub：https://github.com/diggerhq/opencomputer
- 纲领文章：https://opencomputer.dev/blog/cloud-agents-as-fast-as-local/
- Show HN：118 points
- 发布时间：2026-10-30（文章），产品约 7 周
- 当前状态：活跃
