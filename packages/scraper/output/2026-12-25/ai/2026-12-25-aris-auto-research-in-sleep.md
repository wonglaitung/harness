# ARIS ⚔️🌙 (Auto-Research-In-Sleep)

> 仓库：`wanshuiyin/Auto-claude-code-research-in-sleep` — 2026-12-24 GitHub Python trending（40 stars today，非高星但趋势入围）
> 相关论文：arXiv:2605.03042（Hugging Face Daily Paper #1 of the Day）

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆☆/5 | 提出 **Auto-Research-In-Sleep**：把「无人监督的睡眠时间段」立为自治研究的时间容器；并规定 **执行者与评审者必须是两个不同模型**（"The executor drives, an independent model (Codex MCP by default) reviews"）——评审权从配置项升为架构硬约束 |
| 采用广度 | ☆☆☆☆/5 | README 明列 8+ 家 harness 适配：Claude Code / Codex CLI / Cursor / Trae / Antigravity / GitHub Copilot CLI / OpenClaw / DeepSeek Harness；另有独立 CLI、Claude Code 插件、Codex CLI 插件、dsh-aris 插件 |
| 时间新鲜 | ☆☆☆☆/5 | 2026-12 仍在活跃传播（VALSE 2026 已做报告）；HF Daily Paper #1 |
| 社区热度 | ☆☆☆/5 | GitHub trending 入围 + HF Daily Paper #1 + PaperWeekly 转载 + 社区衍生 EasyARIS / SuperARIS |
| **总体判断** | ✅ | **新范式（自治研究流程类）** |

## 技术定义 (What)

**ARIS 是一个方法论，不是一个平台**（README 原文："ARIS is a methodology, not a platform. What matters is the research workflow"）。它以 **纯 Markdown 技能包** 形式分发，不引入任何框架、不做锁定，可在任意 LLM Agent harness 中运行。

核心机制两条：

1. **睡眠时间段即研究时间段**：用户睡觉 → Agent 跑完整研究循环（跨模型评审循环 cross-model review loops、idea discovery、实验自动化 experiment automation）。研究进度不占用人类清醒时间。
2. **执行者 / 评审者跨模型分离**：默认执行者 = Claude Code，评审者 = Codex MCP（独立模型）；README 提供 "alternative model combinations"，含 ModelScope 托管的模型，因此**可以不用 Claude 或 OpenAI 的 API**。

技能内容覆盖真实科研全链：literature search → idea discovery → experiment automation → LaTeX writing → iterative review。

## 行业痛点 (Why)

| 痛点 | ARIS 的回答 |
|------|-----------|
| 自治 Agent 的「自己给自己打分」不可信 | 评审角色强制换模型，消除同模型自我确认偏置 |
| 研究 Agent 框架锁定单一 vendor | 纯 Markdown 技能 + 8 家 harness 适配，可迁移 |
| 「AI 做研究」停留在 demo 与论文复现 | 把研究拆成可反复跑的循环，且循环在无人在场时进行 |
| 夜里闲置的算力/订阅额度 | 把睡眠时段变成研究算力窗口 |

## 旧范式 vs 新范式

- **旧做法**：研究 Agent 是「框架 + 单一模型」的产品，人在环内逐步批准；评审就是让同一个模型再看一遍自己的输出；prompt/workflow 与某个厂商 SDK 深度绑定。
- **新做法**：研究流程本身是**可移植的 Markdown 方法论**（methodology-as-artifact）；评审是一个**独立模型必须承担的架构角色**；研究循环在**用户不在场的时间**持续推进。

## 生产力影响 (How)

- 研究者可以在「今天开题 → 明早看结果」的粒度上并行多个研究方向，而不是每次实验都要人盯。
- 跨模型评审循环可以直接用于**论文自查 / 实验方案自查**，降低同模型自我确认。
- 因为技能是纯 Markdown，团队可以把它 check-in 进仓库版本化（与"技能即代码资产"趋势一致）。

## 采用成本

- **时间**：3 条命令 quick start（README 明示）；已有 ARIS-Code 独立 CLI 与插件，可用 `autoresearch` 单技能简化版（EasyARIS）。
- **金钱**：零框架费用；但跨模型评审意味着至少两个模型的额度（可用 ModelScope 免费/低价模型绕过 Claude/OpenAI API 依赖）。
- **学习曲线**：需要理解「executor vs reviewer」的分工边界；论文/README 提供 direction · paper+code · build 三种运行模式。

## 采用案例

- **SuperARIS**：把 ARIS 工作流给到「常驻 Agent 团队」——主 Agent 协调，工程与写作并行；成员按需读 ARIS 技能与项目上下文；实验用 Codex、idea 与写作 Gemini。
- **EasyARIS**（@Ferry1231）：文献检索 + 实验 + LaTeX 写作 + 迭代评审整合为单个 `autoresearch` 技能。
- **DeepSeek Harness 分支 dsh-aris**：独立的 harness 适配分支。
- **VALSE 2026 报告**：方法论已被学术社区邀请宣讲。

## 风险 / 局限

- **「睡眠中产出」的可验证性**：无人监督产出的研究结论需要二次验收，跨模型评审不等于正确性证明。
- **star 规模不大**（trending 日增 40），生态以中文 AI 社区传播为主（PaperWeekly、VALSE），英文独立讨论较少，采用广度有待外部验证。
- **依赖双模型可用性**：若只有单一 provider，评审者独立性会被削弱到形式。
- **方法论无版本约束**：Markdown 技能易漂移，缺少硬门禁（对比有 CI 校验的 harness-portable 插件方案）。

## 核心线索

- GitHub：https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep
- 论文：https://huggingface.co/papers/2605.03042（arXiv:2605.03042，HF Daily Paper #1）
- 方法论自述：https://wanshuiyin.github.io/Auto-claude-code-research-in-sleep/ARIS_INTRO.html
- 首发来源：GitHub Python trending 2026-12-24
- 发布时间：2026 年内持续迭代；HF Daily Paper #1 为该文时间窗
- 当前状态：活跃（多 harness 适配持续新增）
