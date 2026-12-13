# TokenEconomizer — Experience-Driven Black-Box Cost Control for Coding Agents（经验驱动的黑盒成本控制：成本成为跨会话可积累的仓库级资产）

## 技术定义 (What)
TokenEconomizer 是 Microsoft Research + UC Berkeley 出品的编码 Agent 插件（支持 Claude Code / Codex / GitHub Copilot CLI / Pi）。它不改模型、不改权重、不改 Agent 代码，而是在"仓库 × 会话"这一维度上积累经验，用三个机制持续压缩 token 成本：(1) Micro-skills——从跨会话重复出现的失败中自动提炼"这个仓库怎么跑"的事实（如 `python -m pytest` 而非 `pytest`），三次确认后写入会话开头，被后续会话反驳则删除；(2) Tool pruning——统计工具在至少 2 个会话/10 个 prompt 内从未被使用，就通过 Agent 自身设置把它从上下文里摘掉，一条命令可恢复；(3) Failure-loop intervention——当一回合反复撞同一种错误，判官模型以 ≥0.7 置信度判定"卡住"，则注入一次改道提示，且永不主动中止回合。核心方法论是：把"成本"当作一个可以在会话之间被学习、被反驳、被回滚的一等状态，而不是单次调用的静态优化。

## 行业痛点 (Why)
编码 Agent 被设计成"完成任务"，而不是"便宜地完成任务"。开发者年复一年在同一个仓库上跑同一个 Agent，于是三类浪费结构性重复支付：同一个仓库事实被反复重新发现、同一个用不到的工具定义被反复塞进每次请求、同一类失败循环被反复踩进去。现有降本手段（换小模型、砍 prompt、压缩上下文）都是无状态、单次、且以牺牲任务成功率为代价的；而真正的浪费是跨会话的、与具体仓库强绑定的。

## 旧范式 vs 新范式
- **旧做法**：成本优化 = 模型选择 + 上下文压缩。换更便宜的模型、手工精简 system prompt、做一次性上下文裁剪；每一次会话都从零开始，Agent 对"这个仓库怎么工作"没有任何记忆，工具目录全量加载，卡住了就烧 token。
- **新做法**：成本优化 = 跨会话经验积累（Experience-Driven Cost Control）。把每个已完成会话的日志当作训练信号，让"仓库知识 / 工具必要性 / 失败模式"三类状态在会话之间演化。成本节约是复利的：越常用的仓库，单位任务成本越低；且所有机制可逆（事实被反驳即删、工具可归还、只提示不中止），因此成本优化不再是"拿成功率换钱"的零和交易。

## 生产力影响 (How)
论文实测（277 个 SWE-Bench 任务 × 5 组 Agent–模型组合）：平均成本降低 18.4–30.9%，30/30 个"仓库 × 组合"格全部更便宜，且 Pass@1 在 4/5 组合中上升。分项：Claude Code + Sonnet 5 成本 −23.6% / Pass@1 +1.3；Codex + GPT-5.6 Sol −26.1% / +1.6；Copilot CLI + Sonnet 5 −18.4% / +2.6；仅 Opus 4.8 组合出现 −1.0 的成功率回撤（论文如实公布）。Web-Bench 上仍省 16–21%，在两个"每个任务都在新仓库"的安全审计基准上仍省 6–20%——说明收益不只来自仓库记忆。对重度使用编码 Agent 的团队，这是直接可计入工程预算的降本。

## 采用成本
极低。git clone + 两条命令安装插件（Claude Code / Codex 各有自己的 marketplace 命令），Python 3.10+，无需自带 API key、不接触凭证——插件自身的模型调用走用户已有的订阅/登录，且其成本被计入报告。学到的状态存在本地 `~/.tokeneconomizer`。三个机制可独立开关，任一机制失败则静默降级为"未安装"。唯一的环境摩擦是 Claude Code 每次升级后需重跑一次 `toolprune refresh-catalog`。

## 核心线索
- GitHub：https://github.com/microsoft/TokenEconomizer
- 来源：https://github.com/trending/python?since=daily
- 发布时间：2026-12-13
