# Clairic / Clairic-flash — System One Extraction Models（抽取类模型）

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | 明确**自立一个模型类别**：Cloudflare 原文「Clairic is the first model in a new class: System One extraction models」，与已有的 System One **决策**模型（Jev、Cloudflare 自家 Clef）并列。它给出三类输出的清晰分工：数值/取值 → Clairic；从固定选项里选 → Clef；开放文本/推理 → LLM。机制上是「一次并行前向 + 类型化输出空间」，**输出 token 恒为 0** |
| 采用广度 | ☆☆☆/5 | 已作为 `@cf/cloudflare/clairic` 上线 Workers AI 托管（含 Cloudflare-hosted / Vision / 零数据留存）；2026-11-18 进一步开放权重，并新设 Workers AI Superintelligence 团队；上游概念（TypeSafe 的 System One / Jev）已被 Cloudflare 独立复现并扩展成新子类，说明该范式在扩散 |
| 时间新鲜 | ☆☆☆☆☆/5 | 首次公开 2026-10-19，开放权重 2026-11-18，均 < 6 个月 |
| 社区热度 | ☆☆☆/5 | HN 162 分 / 35 条评论（2026-12-01 重登首页）；此前 10-19 发布帖 76 分 / 7 评论 |
| **总体判断** | ✅ | **新范式（自命名的模型类别 + 时间新鲜 + 社区共鸣）** |

## 技术定义 (What)

Clairic 不做「生成」，只做「取值」。你提交两样东西：一段 `state`（非结构化输入，可为文本或图像）和一份 `fields` schema（每个字段声明 `type` / `decimals` / `unit` / `min` / `max` / `step` / `instructions`）。它在**单次并行 pass** 中返回四种类型化结果：

- **抽取值（extracted）**：从输入原样复制的文本，回传 `span` 字符偏移 + `confidence`
- **计算值（computed）**：按类型规则从输入推算出来的数字、日期、时间、时长、列表（如到期日 = 开票日 + 账期；总额 = 货款 + 运费）
- **估计值（estimated）**：输入未明说但有证据支撑的值，返回你声明上下界内的**分布**，含 `median` 与 `p10`–`p90` 的 80% 区间
- **预测值（forecasted）**：时间序列的未来逐 step 值，每个 step 各带自己的 80% 区间

每个字段另附 `p_null`：模型认为该字段在输入中**不存在**的概率。示例中 `"po_number": {"p_null": 1, "value": null}` —— 这是一等公民的「没有」，不是解析失败。响应还带 `passes` 计数（示例为 3）与 `usage.output_tokens: 0`。

## 行业痛点 (Why)

今天大量结构化输出请求被送去前沿 LLM，形状高度重复：*这张发票总额多少？几号到期？逾期几天？这次维修预计多少钱？未来 24 小时流量怎样？* 用 System Two 模型做这些事意味着三重浪费：

1. **付费方向错**：按输出 token 收费，而你要的只是一个数字；
2. **延迟错**：走 CoT 推理要数秒，而这些任务本应亚秒返回；
3. **可靠性错**：返回的是字符串，需要应用层 parse、schema 校验、失败重试；一旦格式跑偏就整条链路作废。

且这些答案大多无法事先枚举——这恰恰是纯「决策模型」（在固定选项里选一个）做不到的，需要 new class。

## 旧范式 vs 新范式

- **旧做法**：prompt 里塞 JSON schema → LLM 逐 token 生成 → 应用层 `JSON.parse` + 校验 + 重试；字段不存在时靠模型「别输出」来控制，不可靠。
- **新做法**：schema 即输出契约 → 一次并行前向直接落在类型空间内 → 输出必然是声明类型的值**或 null**，不可能出现格式错误；缺失判断由 `p_null` 定量给出；不确定性以区间形式交付。

Cloudflare 自己划的分工表：

| | System One: Extract (Clairic) | System One: Decide (Jev/Clef) | System Two (GPT/Claude) |
|---|---|---|---|
| 采样 | 一次并行 pass | 一次并行 pass | 逐 token |
| ML 框架 | 回归 + 抽取 | 分类 | 生成 |
| 输出 | 类型化值 + 校准概率 | 选项 + 校准概率 | 自由字符串 |
| 输出必然合法？ | 是（值或 null，在界内） | 是（必为你的选项之一） | 否，需解析校验 |

## 生产力影响 (How)

- **成本**：计费只算输入（$0.24/M tokens，2026-12-01 前推广价 $0.10/M），示例单次调用 `input_tokens: 655, output_tokens: 0`。
- **延迟**：亚秒级，官方对比为「LLM 推理同一段需数秒」。
- **工程量**：省掉整层 JSON 解析与重试逻辑；span 偏移可直接用于原文高亮/审计。
- **可运维性**：置信度 + `p_null` + 80% 区间，让「该不该信这个值」变成可编程的阈值判断，而不是靠人类抽查。

## 采用成本

- **托管版**：极低。Workers AI 一个模型名 `@cf/cloudflare/clairic`，SDK 里 `env.AI.run` 即可，支持 Python / curl / TS Worker。
- **主要工作量**：把业务字段翻译成 schema（`type` / `unit` / `decimals` / 界与网格 / 自然语言 instructions）。schema 写得越精确，类型约束的价值越大。
- **开放权重版**：需自托管，成本与推理硬件待评估（属新设 Workers AI Superintelligence 团队发布物）。

## 采用案例

- **发票/收据处理**：官方示例从一段发票文本中同时取出 `invoice_number`（span [8,16]）、`due_date`（2026-10-02，由开票日+net 30 算出）、`total`（1080，货款+运费）、`contacts` 列表、`po_number`（→ null），并额外**估计** `days_to_pay` = 30（p10 21 / p90 38）。一次调用完成「抽取 + 计算 + 估计 + 缺失判定」。
- **时间序列预测**：`forecasted` 类型逐 step 输出未来值及各自 80% 区间，可用于流量/需求类预测而非让 LLM 编造数字。

## 风险/局限

- **仍是 preview**：模型卡明确写「AS IS / AS AVAILABLE」，Cloudflare 不作任何可用性与完整性担保，可随时停服且不退款。
- **会犯错，只是不会「格式错」**：原文承认「it can, of course, make mistakes」——类型正确 ≠ 语义正确，高置信度也可能对应错值，需按置信度做阈值与抽样复核。
- **能力边界**：不做推理、不做开放文本。需要「为什么」「该怎么办」这类判断时仍须回落到 System Two 模型，Cloudflare 的建议是三类模型串联使用。
- **价格是促销**：$0.10/M 仅至 2026-12-01，之后回到 $0.24/M。

## 核心线索

- 产品文档（含完整请求/响应示例）：https://developers.cloudflare.com/workers-ai/models/clairic/
- 首发公告：https://blog.cloudflare.com/clairic-extraction-model/ （2026-10-19）
- 开放权重公告：https://blog.cloudflare.com/open-clairic/ （2026-11-18，新设 Workers AI Superintelligence 团队）
- 上游概念来源：TypeSafe「System One Models / Jev」— https://typesafe.ai/blog/introducing-system-one-models-and-jev
- 同门决策模型：Clef — https://blog.cloudflare.com/clef-decision-models/
- HN 讨论：https://news.ycombinator.com/item?id=50710269 （162 分 / 35 评论）
- 发布时间：2026-10-19 首发，2026-11-18 开放权重
- 当前状态：研究预览 / 托管可用 / 权重已开放，生态仍在早期
