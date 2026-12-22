# AAS Core — Agent-Owned Skill Selection + Plan Preview（Agent 自选技能 / 计划预览）

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | **选技能的不是人，是 Agent**：本地目录发现 + agent-owned selection + **plan preview**（动手前先出计划）；且技能目录被同时暴露为 ChatGPT/Codex 插件 + 远程 MCP + 本地 CLI 三种入口 |
| 采用广度 | ☆☆☆☆/5 | 3,899+ 技能、710+ 贡献者、53,000+ stars、skills.sh 安装量徽章、MCP 官方注册表收录、Google `google/skills`、vercel-labs/skills 同赛道并起 |
| 时间新鲜 | ⚠️/5 | 仓库本身有积累（已有 710 贡献者）；**AAS Core 的"Agent 自选"层是新的**，2026-12-21 GitHub Trending 全球 #1 / Python #1 |
| 社区热度 | ☆☆☆☆☆/5 | GitHub Trending Daily 全球峰值 #1（2026-12-21），当日 +826 stars，53k 累计 |
| **总体判断** | ✅ | **新范式（技能分发的所有权转移：人→Agent）** |

## 技术定义 (What)

一个 AI 编码 Agent 的技能库（每个技能 = 一个 `SKILL.md`，如评审 PR、规划数据库迁移），加一个叫 **AAS Core** 的目录层：

- **local catalog discovery**：技能目录在本地可发现（不依赖厂商市场）；
- **agent-owned selection**：Agent 自己从 3,899 个技能里挑，而不是人先装好；
- **plan preview**：Agent 先展示「我打算用哪几个技能、按什么顺序」，人确认后再执行；
- 入口三态：ChatGPT/Codex 插件、远程 MCP（只读目录）、本地 CLI（`gh`/`npx skills`），可**固定到某个 release**。

## 行业痛点 (Why)

1. **技能库爆炸后，人不可能浏览 3,899 个技能**——选择权必须交给已经理解任务的 Agent。
2. **自动选技能 = 自动扩大攻击面**——因此必须配 **plan preview** 把「选」和「跑」之间插一道人类可见的门。
3. **技能分发被厂商市场垄断**（Harness 内插件商店）；AAS Core 走的是**注册表/目录中介**路线，且在竞争厂商的 Harness 里发布。

## 旧范式 vs 新范式

- **旧做法**：人浏览 awesome-list / 插件市场 → 手动安装 → 祈祷 Agent 用对。
- **新做法**：**人只做审批**；Agent 在本地目录里发现候选 → 声明选择与顺序（plan preview）→ 人确认 → 执行；安装可 `pin 到 release` 保证可复现。

## 生产力影响 (How)

- 技能选择从「人的检索问题」变成「Agent 的规划问题」；
- plan preview 让「Agent 挑错技能」这一新型故障模式**在消耗 token 之前**被看见；
- 固定 release 的技能安装 = 技能供应链可复现。

## 采用成本

低（`gh` / `npx skills` / MCP 三选一）。成本在于**治理**：3,899 个技能的质量与安全审核不可能逐条人读（参见 SkillSpector / SkillEvaluator 类工作）。

## 采用案例

- **ChatGPT/Codex 插件**：在对话里直接问「哪个技能适合我给网站做无障碍审计？」→ 目录返回候选。
- **远程 MCP**：Cursor / VS Code / Claude Code / Codex 只读接入全量目录。
- **同赛道信号**：`google/skills`（Agent Skills for Google products, 109★/day）、`vercel-labs/skills`（`npx skills`, 117★/day）——**"技能库+目录"已成标准形态**。

## 风险/局限

- **信任坍塌**：3,899 技能中任何一条被投毒即全库信任受损（leaderboard/skill-registry 攻击面已被实测）。
- **agent-owned selection 的可审计性**：选择理由是否留痕？plan preview 是否可被绕过？
- 仓库成熟度高（53k★）→ 关注其是否已进入"成熟项目"区间；新意集中在 AAS Core 的 Agent 自选层，**建议只跟踪该层**。

## 核心线索

- GitHub：https://github.com/sickn33/agentic-awesome-skills
- 目录站：https://aaskills.tech/core/
- 发布状态：registry-sync v23.0.0 / skills=3899 / 53378★ / updated 2026-12-21
- 当前状态：**活跃（Trending 全球 #1）**
