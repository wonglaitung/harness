# CUGA Events + Channels — Signal-Initiated Agent（从信号启动而非从提示启动）+ Answer-in-Originating-Thread

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | 明确把「Agent 的启动条件是信号，不是提示」立为设计命题，并给出三分法启动源（CRON / PUSH / POLL）+ Channels 让产出回到「问题被提出的那个 thread」。配套一条反直觉的投递纪律：**无变更则完全不发言**（"工作在发生，只有相关信息才被投递"），且 1.5 秒的轮询检查在无 LLM 参与下完成 |
| 采用广度 | ☆☆☆/5 | CUGA 本身是 IBM 开源 harness，AppWorld / WebArena 曾列第一；同一 Agent 已覆盖 Discord / Slack / WhatsApp / Telegram / Web chat 五个 Channel，构成跨应用一致性 |
| 时间新鲜 | ☆☆☆☆/5 | 2026-12-09 发布（HF 官方博客），< 1 周 |
| 社区热度 | ☆☆☆/5 | HF Research 官方博客；该工作被明确表述为对 OpenClaw（2026 初流行）企业化路径的回应，属有上下文的接续 |
| **总体判断** | ✅ | **新范式（Agent 触发与投递层）** |

## 技术定义 (What)

CUGA（Configurable Generalist Agent）是 IBM 的开源 Agent harness：自己制定计划、执行工具与代码、逐步校验，内建工具（OpenAPI / MCP / LangChain）、策略、子 Agent 与模型设置，`pip install cuga` 后只需编写 Agent 本身。

新增两件「给它耳朵和嘴」的能力：

1. **Events —— Agent 由信号启动，三种触发源**
   - **CRON**：按时钟（如 09:00 日报）
   - **PUSH**：外部系统变更即触发——42 个内置触发源，或任意 webhook（GitHub star → 约一分钟内播报一行）
   - **POLL**：由 CUGA 主动检查某个工具（每 30 分钟一次，1.5 秒完成、**不经过 LLM**，发现两条变更）

2. **Channels —— 同一个 Agent 在团队已在用的聊天应用里作答，且回答落在问题被提出的那个 thread**（Discord / Slack / WhatsApp / Telegram / CUGA web chat）。被问到时先回「On it」，答案随后出现在同一个 thread 里。

## 行业痛点 (Why)

大多数 Agent 守在聊天窗口里，只在有人输入时回答。它们是很好的听众，但从不先开口。而交给 Agent 的大多数工作并不是一个「问题」：等你打开 GitHub，昨天已经多了 6 个 PR、8 个 issue。

结果是 Agent 的实际价值被「人是否想起去问它」这个频率上限所截断，而不是被它自身能力截断。

## 旧范式 vs 新范式

- **旧做法**：Agent = 请求-响应式聊天机器人。人必须先想起、先开窗口、先写提示；产出落在另一个标签页里，需人工搬回协作流。定时与事件驱动靠外部 cron / 脚本拼接，Agent 本体不感知时间与外部事件。
- **新做法**：启动条件改为「信号」（CRON / PUSH / POLL）。产出走 Channels 回到团队已有聊天应用，并留在原问题的 thread 内——「答案的落点是问题被提出的那个 thread」，而不是再多一个标签页。样例中四种唤醒方式覆盖一整天：09:00 时钟、star 时 webhook、每 30 分钟轮询、以及人类提问。

## 生产力影响 (How)

- **前置条件从「记得问」变为「事件发生」**：团队不必改变协作习惯，Agent 把「读遍所有通知」这件事接走——样例 Agent 只读 GitHub，不评论、不加标签、不合并，定位为「替你读完所有通知的同事」。
- **无噪音即在创造价值**：大部分检查没有变更时不发言，噪声控制被写进设计而非留给用户配置。
- **企业化差异点**：明确以共享自动化、只读权限、管理员可见每次运行，作为 OpenClaw 式个人常驻 Agent 向团队迁移的答案。

## 采用成本

低。`pip install cuga` 后只需写 Agent（工具、策略、子 Agent、模型设置内置）。需要额外的工作是：为所用聊天应用配置 bot 与频道（Discord 三频道样例）、以及为 PUSH 配置 webhook / 内置触发源。POLL 检查可见地做了「无 LLM 的廉价变更检测」，控制轮询成本。

## 采用案例

- **GitHub Watcher（官方样例）**：监控 CUGA 仓库并只读地向 Discord 三频道汇报。09:00 日报进 #cuga-news；有人 star → 约一分钟 webhook 播报；每 30 分钟 1.5 秒轮询发现一开一关两条 issue；维护者在 #ask-cuga 提问，bot 先回 "On it"，稍后在同一 thread 给出答案。还可回答「总结 PR #1112 给评审看」「今天 CI 挂在哪」「哪些 issue 适合新人」「比较最近两个 release」。

## 风险/局限

- **推送式 Agent 的注意力预算无人核算**：设计上强调「只投递相关信息」，但「相关」由 Agent 判断；一旦判断偏移，就会从「替你读完通知」变成「新增一个通知源」。
- **POLL 与 CRON 的成本虽被压低（无 LLM 的 1.5 秒检查），但 PUSH 路径的事实性仍依赖 Agent 推理**，误报在聊天应用里比在网页里更难撤回。
- **只读是样例的选择而非框架的强制**：把权限收窄到只读是采用方纪律，写权限 Agent 一旦接上同一套 Channels，爆炸半径随频道数放大。
- **thread 归属需要稳定的会话映射**：跨多聊天应用维持「同一 thread」语义，在迁移或频道重组时可能失配。

## 核心线索

- GitHub：https://github.com/cuga-project/cuga-agent
- 项目站：https://cuga.dev/
- 首发来源：Hugging Face Blog（IBM Research）https://huggingface.co/blog/ibm-research/cuga-agents-that-wake-up
- 发布时间：2026-12-09
- 当前状态：活跃（Events / Channels 为新增能力）
