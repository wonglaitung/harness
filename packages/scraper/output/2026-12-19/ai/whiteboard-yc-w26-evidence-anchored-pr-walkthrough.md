# Whiteboard (YC W26) — Evidence-Anchored PR Walkthrough（图表/视频必须锚定到代码，每条主张必须链接到来源）

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | 提出一种**评审产物的约束契约**：①「每张架构图/每段视频必须链接到其下方的真实代码」；②「每条关于需求或设计决策的主张必须链接到其来源（比如你当时给 Agent 的 prompt）」；③ Agent 把 **traces + evidence 随代码一起 push**（`wb` CLI 或 MCP） |
| 采用广度 | ☆/5 | YC W26 早期产品，仅自身 + 自有 AST diff 库（diffr, Rust） |
| 时间新鲜 | ☆☆☆☆☆/5 | 2026-12 Show HN（YC W26 批次） |
| 社区热度 | ☆☆/5 | Show HN **61 分**（>50 阈值，早期项目被社区勉强验证）；YC W26 背书 |
| **总体判断** | ✅ | **新范式（评审产物层）** |

## 技术定义 (What)

Whiteboard 把 PR 评审从「读 diff」改成「看一条可点开的走查」：先用视频 / 架构图建立骨架，点击任意一处即可展开其下方代码；未改动的代码自动折叠（自有 Rust AST-based diff 库 `diffr`，可过滤到变更的某一部分、可跳转定义）。Agent 通过 `wb` CLI 或 MCP 把**它自己的 trace 与证据**随代码一起提交，于是评审者能读到「这条设计决策背后的 prompt」。可以直接在图上、页面上或某一行代码上评论并批准，`@devbot` 可回答，GitHub App 把线程同步回 PR。

## 行业痛点 (Why)

Agent 写码速度远超人类读码速度，「10,000 行 PR」成为常态。传统 diff 视图既不表达**意图**也不表达**依据**：评审者看不到当初的需求是什么、为什么这么改、改的人（或 Agent）凭什么这么判断。结果评审退化为走过场（橡皮图章），或者干脆不评审。

## 旧范式 vs 新范式
- **旧做法**：diff-only 评审 + 口头/文字描述意图；文档与代码分离且漂移；Agent trace 在会话结束后消失，无从追溯。
- **新做法**：评审物 = 图表/视频 + 可点开代码 + 可点开证据；「主张-来源」链接是**硬约束**（Every claim must link to its source），不是建议；Agent 的 trace 成为 PR 的一等附件。

## 生产力影响 (How)
把「这个改动对不对」的评审前置条件（意图、依据、影响面）做成产物本身的一部分。对 FDE / PM / 非工程角色的变更尤其关键——可以「先看它在做什么，再决定要不要读 diff」。可用作代码库的活文档（living documentation），或「自上次查看以来的一切变更」摘要。

## 采用成本
- GitHub 登录 + GitHub App（或自带 token）；团队 <5 人及开源免费；Team 免费至 1/31 后 $20/用户/月。
- Agent 侧需接管 `wb` CLI 或 MCP 以推送 trace/evidence；自托管目前 alpha，开源待安全加固后。

## 采用案例
- 开源部分：Whiteboard Desktop（github.com/devdotfast/whiteboard，含 `diffr` 库）。
- 「把用户影响连到代码」：拖动视频 scrub 时间轴，跟随代码路径从 frontend 到 backend。

## 风险/局限
- 「每条主张都要链接来源」对 Agent 是新的合规负担，可能退化为形式主义链接。
- 产品化早期（自托管 alpha、开源未发布），依赖单一方。
- 与 gstack 等「自带证据的 PR」路线部分重叠，差异在于可视化走查与 AST diff。

## 核心线索
- 官网：https://whiteboard.build/
- GitHub：https://github.com/devdotfast/whiteboard
- 首发来源：Show HN（61 points），YC W26
- 发布时间：2026-12（Show HN）
- 当前状态：试验中（YC W26，商业产品 + 部分开源）
