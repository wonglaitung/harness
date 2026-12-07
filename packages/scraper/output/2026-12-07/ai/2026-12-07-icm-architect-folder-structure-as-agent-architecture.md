# icm-architect — Folder-Structure-as-Agent-Architecture (ICM)

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆☆/5 | 明确提出 "Interpretable Context Methodology"：用**编号文件夹/层级/markdown** 承载 Agent 的时序、作用域与状态，替代编排代码。定义三原语 sequence / shelf / catalog 与五种可嵌套 form，机制命名完整 |
| 采用广度 | ☆☆/5 | 遵循开放 Agent Skills 规范，同一份 SKILL.md 可在 Codex / Gemini CLI / Claude Code / Cursor / Copilot / Hermes 等处运行；但跨项目引用尚早 |
| 时间新鲜 | ☆☆☆/5 | 方法论文 arXiv:2603.16021（2026-03）为概念首发，**技能化分发形态为 2026-12 新发布**；概念 ≤9 个月，工具形态 <1 个月 |
| 社区热度 | ☆☆☆☆/5 | GitHub Trending Python **单日 +2723 stars**（本次抓取最高），有独立社区 Clief Notes |
| **总体判断** | ✅ | **新范式**（概念创新 + 时间新鲜 + 社区共鸣三项成立） |

## 技术定义 (What)

ICM 把"Agent 编排"从代码层搬到**文件系统层**：编号文件夹本身编码执行顺序（01 → 02 → 03），目录层级编码上下文作用域（子目录只在其路径下可见），markdown 文件编码状态。一个 Agent 在正确时刻读取正确的文件，即可完成多 Agent 框架的工作；同时任何人类打开文件夹就能看到系统当前处于哪一步。

`icm-architect` 是这个方法的**生成器技能**，两种模式：

- **Build**：从你对工作流程的口述中提取已有结构（阶段、检查点、稳定 vs per-run），选出最小的 workspace 形态并脚手架化。
- **Restructure**：审计既有文件夹/仓库/vault，把每个文件分类为 catalog / contract / factory / product / dead，算出引用关系，产出迁移图待批准后执行并校验。

三原语：**sequence**（编号步骤，上一步输出即下一步输入）、**shelf**（同构文件组成的目录）、**catalog**（指向下层的短文件）。五个 recipe：Pipeline、Record library、Knowledge bundle、Context map、System map，可互相嵌套。

## 行业痛点 (Why)

主流多 Agent 框架（图/状态机/消息总线式编排）有三个结构性缺陷：

1. **状态在内存里** —— 崩溃或换会话即丢失，人无法检视"现在跑到哪了"。
2. **编排逻辑是代码** —— 非工程师读不了，调试需要读源码。
3. **不可审计** —— Agent 为什么在这一步做这个决定，没有可回滚的物证。

## 旧范式 vs 新范式

- **旧做法**：用编排代码定义 Agent 流程（workflow DSL / graph / 多 Agent 角色对话），上下文靠 harness 注入，状态靠 checkpoint 序列化，进度靠日志。
- **新做法**：用**目录结构**定义流程。每步以 `check`（人或脚本或小模型）收尾，防止错误在下一步被放大；每份产物用 **walk test** 验收 —— 一个**没有任何记忆**的 Agent 仅凭文件就必须能定位、行动、并汇报状态。

## 生产力影响 (How)

- **去 vendor 锁定**：workspace 是纯文件夹 + markdown，入口文件 `AGENTS.md` 是多数 Agent 默认读取的名字，其他工具靠一行指针兼容。换模型、换 harness 不需要重写流程。
- **把"Agent 在干嘛"变成可 grep 的问题**：`dead` 文件分类与引用检查脚本直接给出"哪些产物已无人引用"，可安全清理。
- **多 Agent 坍缩为单 Agent**：减少角色间消息传递的 token 开销与失真。
- **知识包带引用校验**：Knowledge bundle 形态要求每条引文回查源文件（附带脚本），把"会不会编造引用"变成可执行检查。

## 采用成本

- **时间**：单 workspace 脚手架分钟级；Restructure 模式需要对既有仓库做一次人工批准的迁移，半天到数天。
- **学习曲线**：低-中。需要理解"结构即架构"的思维转换，但无需学新 DSL。
- **依赖**：无。脚本为可选标准库 Python 3，无 shell 的 Agent 可跳过。
- **许可**：MIT。

## 采用案例

- **单 GPU 研究自动化**：Pipeline 形态承载"实验 → 评测 → 报告"，每步 check 拦住跑偏的训练配置。
- **转录/调研知识包**：Knowledge bundle 形态要求每条引用通过 `scripts/` 回查源文件，适合投研、法务、尽调等"引用必须可核"的场景。
- **既有 vault 重构**：Restructure 模式把长期堆叠的笔记/仓库分类为 catalog/contract/factory/product/dead 并迁移。

## 风险/局限

- **结构性过度设计风险**：ICM 的收益依赖任务本身有清晰阶段；探索型、高度非线性的工作被强行编号会把偶发路径压成假线性。
- **文件系统语义上限**：并发写同一文件夹、需要事务或强一致性的场景，文件夹不是数据库。
- **walk test 是软标准**：不同 Agent 的"仅凭文件能否定位"可能有主观解释空间。
- **stars 增速 ≠ 生产验证**：单日 2723 stars 属爆发式关注，尚无大规模生产部署证据。

## 核心线索

- GitHub：https://github.com/RinDig/icm-architect
- 论文：https://arxiv.org/abs/2603.16021（Van Clief & McDermott, 2026-03）
- 规范：https://agentskills.io（Agent Skills 开放格式）
- 首发来源：GitHub Trending Python（daily），2026-12-07 抓取，+2723 stars today
- 发布时间：论文 2026-03；技能仓 2026-12
- 当前状态：活跃（爆发式关注期）
