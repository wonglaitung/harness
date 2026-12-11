# MiniMax Code（mcode, v0.8.5）

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | 明确提出 **Whole-System Efficiency** 三层框架（Token / Attention / Leverage Efficiency）+ **non-inferiority quality gate**（质量不劣化才准入比成本），并把"人类注意力税"（attention tax）作为一等成本项。这不是"版本升级"，是 harness 评价体系的重新定义。 |
| 采用广度 | ☆☆/5 | MIT 开源、多语言 SDK、ACP 多编辑器宿主，但发布极新，尚无第三方独立集成计数。 |
| 时间新鲜 | ☆☆☆☆☆/5 | arXiv 2612.13801 技术报告 + v0.8.5，2026-12 发布。 |
| 社区热度 | ☆☆☆/5 | GitHub TypeScript trending **+413 stars/day**（2026-12-11）。 |
| **总体判断** | ✅ | **新范式（概念创新 + 时间新鲜 + 社区共鸣 三项满足）** |

## 技术定义 (What)

三层效率模型（论文原文分法）：

1. **Token Efficiency** — 消灭"二次方级上下文重读"。落地为默认开启的 **PTC（程序化工具调用）**：agent 不再每回合只调一个工具，而是在内嵌 QuickJS WebAssembly worker 里写沙箱 JS 程序，批量并行跑 `read`/`grep`/`glob`/`web_fetch`，在本地过滤大输出，只把紧凑结构化结果喂回模型上下文。配合 session 级 `store`/`load` 与可复用脚本，把多步状态挪出 prompt 历史。
2. **Attention Efficiency** — 用**非对称模型协同**把开发者从多窗口监工里解放：`/btw` 允许在长回合进行中从最近提交边界问侧问题而不污染主对话；subagent（explore/worker/verifier）分担有界子任务；`/advisor` 挂第二个模型做架构复查。
3. **Leverage Efficiency** — 把验证过的工作流打包成 skill / plugin / Mini App，跨任务复利。

**评测核心**：不是"分更高"，而是 **non-inferiority gate**——质量不劣化是前置门槛，门内比"每单位稀缺资源交付的被接受工作量"。

## 行业痛点 (Why)

Harness 被当成"模型的薄壳"，选型只看模型分。论文给出反例：**同一个 M4 checkpoint 跑 8 个主流 coding harness、230 个任务，tier-1 分数收敛，但 per-task token 成本相差近 3 倍**。

而"省 token"本身可能是坏账：一个靠榨干用户来省算力的 agent 只是把账单**转嫁给人类注意力**——多窗口盯屏、反复确认、手动收拾烂摊子。只看 token 单价或只看准确率，都会选错 harness。

## 旧范式 vs 新范式

- **旧做法**：质量分与成本分两张表并列，读者自己心算权衡；效率 = 每 token 单价 / 每任务耗时。
- **新做法**：先设质量不劣化门禁，门内把 Token / 人类注意力 / 可复用杠杆三层同时压到帕累托前沿上，并公开"没有 harness 能用更少 token 拿到更高分"。

## 生产力影响 (How)

- README 自称：**以 57% 更少的 token 达到 Claude Code 同级前沿质量**（每任务 token 成本不到一半），且在 230 任务上无 harness 能在更少 token 下得分更高
- PTC 把"每回合一次工具调用"变成"每回合一批"，大输出在沙箱内过滤 → 直接砍掉二次方上下文重读
- `/btw` 侧问答：长回合不必中断，解决"想问一句就得等"的注意力浪费
- `mcode exec` / `exec review` 让同一 runtime 进 CI 与批量评测

## 采用成本

- **时间**：`git clone` + `mcode` 即可；需 Node 22.19+/24.2+/25/26
- **金钱**：MIT 许可免费；可用 MiniMax Token Plan 或自带 4 协议 key（OpenAI / Anthropic / Gemini / MiniMax），**不必换用户已有 provider**
- **学习曲线**：PTC（`run_code` + `store`/`load`）与 Bunny coordinator（预览态：SQLite 工作状态账本 + `/space` 并行工作线 + Assignment 委派）是两个全新抽象，需要适应

## 采用案例

- 多宿主：交互式 TUI（`mcode`）/ headless CI（`mcode exec`）/ TypeScript SDK / Python SDK / ACP 编辑器服务，全部驱动同一本地 runtime 与同一持久会话库（`~/.minimax`）
- 远程 MCP OAuth + `tool_search` 渐进披露：超过 64 个 MCP 工具时按需加载 schema

## 风险/局限

- **自评口径**：57% token 节省与帕累托结论出自自家技术报告，尚无独立第三方复现
- **预览态抽象**：Bunny coordinator 标注 Preview，API 可能变动
- **PTC 复杂度**：让模型写 JS 编排工具会引入一类新失败模式（脚本 bug 而非调用 bug），需 `--no-ptc` 回退路径兜底
- **自托管成本**：托管服务需账号授权与网络，Bunny 的 SQLite 状态账本在超长会话下的膨胀未披露

## 核心线索

- GitHub：https://github.com/MiniMax-AI/minimax-code
- 技术报告：https://arxiv.org/abs/2612.13801（Harness Engineering for Agent Efficiency）
- 首发来源：GitHub TypeScript trending，413 stars today（2026-12-11）
- 发布时间：2026-12（v0.8.5）
- 当前状态：活跃，Bunny coordinator 为 Preview
