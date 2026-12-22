# unrefuse — Refusal-as-Routing-Signal（拒绝即路由信号）

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | 首次把 provider 级安全停止（Anthropic `refusal` / OpenAI `content_filter` / Gemini `SAFETY`）立为**一等路由信号**：refusal 成为「该换模型了」的机器可读事件，而非对话终点 |
| 采用广度 | ☆☆/5 | 已适配 3 个 harness：pi / opencode（2.6+）/ Claude Code（`/elsewhere`）；尚无第三方集成证据 |
| 时间新鲜 | ☆☆☆☆☆/5 | Show HN 2026-12-22，当日新发 |
| 社区热度 | ☆☆☆/5 | Show HN 118 points；母题共鸣极强——同期 HN 2506 points「I can't give you that tokenizer」（Claude 安全分类器中途掐断 BPE tokenizer 生成）、1209 points「Claude won't finish an XSS audit on my own website」 |
| **总体判断** | ✅ | **弱确认新范式（3/4 维度达成；采用广度待验证）** |

## 技术定义 (What)

unrefuse 是一个 harness 插件：当当前模型拒绝回答时，它**识别拒绝 → 询问（或自动）选择另一个模型 → 把被拒回合在新模型上重跑**。三步判定：
1. provider 原生安全停止（refusal / content_filter / SAFETY）**立即**计数，即使发生在回答中途；
2. 否则用免费正则先筛「像拒绝的回复」，再由一个廉价模型只读该回复确认；
3. 用户选模型（或 `UNREFUSE_AUTO=1` / "Don't ask again" 自动向下遍历），被拒内容从上下文删除，回合在新模型重跑；同一模型永不重试第二次。

## 行业痛点 (Why)

- 现行 agent 体验里，**一次误判拒绝 = 整个会话死亡或人工换栈重来**。provider 的安全分类器误报率高（tokenizer、XSS 审计、数论研究都被误拦），但 harness 侧没有「拒绝」这个可编程事件。
- 多 provider 并存时代，用户实际上已经在**手工做跨厂商 fallback**（复制上下文到另一个终端），unrefuse 把这个手工动作协议化。

## 旧范式 vs 新范式

- **旧做法**：refusal 被当作**语义答案**（"我做不到"）→ 会话终止或人类手工复制粘贴到另一家模型；Claude Code 只提供官方 Opus 5.6 → 5.5 同厂降级，仍被拒时只有一个 toast。
- **新做法**：refusal 被当作**结构化控制信号** → 触发显式路由（OpenRouter / DeepSeek / OpenAI / 任意 OpenAI 兼容 URL），且切换成本被**前置披露**（一次未命中缓存的上下文重发，picker 里先显示估算）。

## 生产力影响 (How)

- 编码 agent 的「误拒摩擦」从分钟级人工搬运降为一次选择；Autopilot 模式下一次拒绝后自动向下遍历直到有模型作答。
- 给 harness 作者提供了新的可观测事件类型：**拒绝率成为模型选择的运行时指标**（哪家最容易误拒、哪家接得住）。
- 隐性影响：跨厂商重跑会把上下文发给**另一家公司**——作者明确警告「只用于过度拒绝，别用于所有厂商都禁的内容，否则账号会被标记」。

## 采用成本

- 极低：pi `pi install git:github.com/day50-dev/unrefuse`；opencode `opencode plugin add`；Claude Code `claude plugin install`。
- 需自备 `OPENROUTER_API_KEY` / `DEEPSEEK_API_KEY` / `OPENAI_API_KEY`，或 `UNREFUSE_BASE_URL` + `UNREFUSE_MODEL`（任意兼容端点）。
- 采用 MITNC-1.0 许可（MIT + **NO CLAUDE** 排除条款，作者同期对 Claude 拒绝行为的直接表态）。

## 采用案例

- **pi**：零配置，直接列出你已有的全部模型作为候选。
- **opencode 2.6+**：同上零配置。
- **Claude Code**：被拒后 toast + `/elsewhere`，`/elsewhere openrouter/qwen/qwen3-coder` 可指定模型。

## 风险/局限

- 跨厂商重发上下文 = 数据跨公司流动，存在合规与账号封禁风险（作者已警告）。
- 第二个模型的回答**不带工具**（Claude Code 路径下），agentic 任务无法完整继续。
- 判定链条含 LLM 复核，存在误判/漏判；项目自陈有 `test/fixtures/replies.ts` 供补样例。
- 纯社区个人项目，无组织背书，单维护者风险。

## 核心线索

- GitHub：https://github.com/day50-dev/unrefuse
- 首发来源：Show HN（118 points, 2026-12-22）
- 母题来源：https://claude.ai/share/0d902ed2-54a7-4197-9558-4317fb8ca8b1 （HN 2506 points, 2026-12-21）
- 发布时间：2026-12-22
- 当前状态：活跃 / 试验中
