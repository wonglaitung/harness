# LifeOS — Install-by-Agent Harness（安装即提示词 / Current→Ideal State）

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ★★★☆/5 | 「安装是一种提示词而不是脚本」是真正的分发方式变更；「当前状态→理想状态」被立为整个 harness 的主线抽象，而不只是某个 feature。但大量自造命名层（TELOS/Arbol/Bunker/ISA/Cortex/Synapse/Atlas/Ledger/Pulse）降低了可迁移性 |
| 采用广度 | ★★/5 | 作者自带影响力（fabric 作者，README 提及 ~17K stargazers），有 Discord 社区与独立官网站点；但未见第三方项目引用其协议 |
| 时间新鲜 | ★★☆/5 | 项目持续在 release，但并非 <6 个月首发；属于"长期演进的个人项目近期进入 trending" |
| 社区热度 | ★★★/5 | GitHub 体量大、star-history 图表需自托管（因 API 超时），说明 stargazer 数量级较高；但未见 HN 高分讨论 |
| **总体判断** | ⚠️ | **观察中**：分发语义（install-by-agent）具备范式意义，但产品边界与安全模型尚不稳定 |

## 技术定义 (What)
LifeOS 是一个"通用 AI Harness"，不自带模型、不自带运行时，跑在 Claude Code / Cursor / Codex / Hermes 之上。它补齐的是宿主缺失的那层：持久记忆、97 个 skills、hook 系统、以及一套把"当前状态→理想状态"作为主循环的自我改进结构。

## 行业痛点 (Why)
通用 coding harness 每次会话都从零开始——不知道你是谁、你要去哪、你认识谁。补这块要么靠手写 CLAUDE.md 和一堆散装脚本，要么依赖厂商托管的记忆（不可携、不可审计）。LifeOS 试图把它做成可版本化、可携、可自我修改的一层。

## 旧范式 vs 新范式
- **旧做法**：`curl | sh` 或 npm 安装工具；记忆靠手写 CLAUDE.md；能力靠逐个装 skill。
- **新做法**：把一段 URL 交给你的 Agent ——"Read https://ourlifeos.ai/install and install LifeOS for me"，由 Agent 读文档、逐项征求许可、完成配置；系统随后以"当前→理想状态"为主线自我修改。

## 生产力影响 (How)
对个人重度 Agent 用户，它提供了一个「上下文可携 + 自改」的完整参考实现，省掉从零拼装记忆层与 skills 的时间。对团队则价值有限：作者明确声明「任何组件与整体系统的安全性都不保证，责任在用户」，安装器甚至在动手前强制用户回答"你是否理解风险由你承担"。

## 采用成本
- 依赖：高阶 coding harness（Claude Code 最成熟）+ bun。
- 迁移：升级前须手动 `cp -r ~/.claude ~/.claude-backup-$(date +%Y%m%d)`；`USER/` 目录不会被覆盖，settings 为 merge 而非 overwrite。
- 学习：需读懂十余个自造命名层，文档分散在站点与仓库。

## 采用案例
- 作者本人：以 Claude Code 为最常测路径，自述"系统会基于学到的东西修改自己"。
- 社区：Discord + GitHub Discussions；`/skills` 目录公开 97 个 skills 供挑选。

## 风险/局限
- **安全责任被显式外推**：README 大写警告"security features 逐版本增删改"，且安装器要求用户确认自行担责。这在个人玩具可接受，在团队/生产不可接受。
- **命名负担**：TELOS / Arbol / Bunker / ISA / Cortex / Synapse / Atlas / Ledger / Pulse 等自造词缺乏与外部概念的映射，迁移成本高。
- **非协议化**：与 Agent Skills 开放标准、MCP 等的兼容性未在 README 中说明，存在锁定到"作者个人品味"的风险。
- **成熟度**：作者自述"constantly in flux"。

## 核心线索
- GitHub：https://github.com/danielmiessler/LifeOS
- 官网/安装页：https://ourlifeos.ai/install
- 文档：https://docs.ourlifeos.ai
- 发现来源：GitHub Trending TypeScript（weekly）
- 当前状态：活跃（个人项目，高频变动）
