# Decision-Model-as-Prefill-Only（决策模型即 prefill 单趟）

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | 「决策模型」不是新名字（Jev 13 周前已有），但**「跳过 decode、output_tokens=0」的机制解释**是本篇首次系统给出 |
| 采用广度 | ☆☆☆☆☆/5 | 决策模型已占 OpenRouter **全部请求的 21%**；三家独立供给：TypeSafe Jev、Gradiated linden-1、OpenAI Decisions API |
| 时间新鲜 | ☆☆☆☆☆/5 | Jev 首发约 2026-09（13 周前），本篇 2026-12-21，仍在 6 个月内 |
| 社区热度 | ☆☆☆☆/5 | HN 163 points（正处上升期）；linden-1 阅读量级 + OpenRouter 用量数据交叉验证 |
| **总体判断** | ✅ | **新范式：把「结构化输出」从提示词技巧下移到推理引擎层** |

## 技术定义 (What)

决策模型不是「让 LLM 输出 JSON」，而是把 LLM 的 **decode 阶段整个删掉**：输入 token 过一次 forward pass，在 prefill 结束时直接读出每个候选项的 logit 概率，`output_tokens` 恒为 0。模型权重不变，只改推理实现。返回的是「选项 + 概率 + 置信度」，而非文本。

对比实测（同一问题，三选一）：
- Gemma 4 31B：**171 output tokens**，输出一段散文
- linden-1：**0 output tokens**，输出 `{"choice": "No", "confidence": 0.162, "probabilities": {...}}`

## 行业痛点 (Why)

任何要在 LLM 输出之上做动作的软件系统，都需要**结构化结果而非自由文本**。旧做法（prompt 要求返回 JSON + 解析 + 重试 + 校验）在每个环节引入延迟、token 成本与解析失败。重复性高吞吐决策（内容审核、安全判定、工单路由）被这套开销拖累。

## 旧范式 vs 新范式

- **旧做法**：把生成式 LLM "hack" 成分类器 —— 要求输出 JSON，然后 parse + validate + 重试。gemma 4 31B 回答一个三选一问题要生成 171 个输出 token。传统 ML 分类器则以训练/标注流水线换取固定决策边界。
- **新做法**：决策模型 = prefill-only 模型。跳过 decode，单次 forward pass 得到每选项的**有校准概率**（ECE 均值 **0.030**，对比 Jev 1.14 的 0.067、GPT-6 Luna 的 0.093）。延迟 53ms 起（~150 token 审核请求）。且可在**一天内**用 31B 级基础模型微调出超过专用竞品的模型。

## 生产力影响 (How)

决策成为可独立度量、可独立优化的工程对象：有概率可设阈值、有 ECE 可校准、有 ms 级延迟预算。对 Agent 而言，这意味着「路由 / 门控 / 审核」这些高频小决策可以从主模型里剥离成便宜、确定、快的独立端点（OpenAI Decisions API、Gradiated SystemOne API 均已存在）。

## 采用成本

低。已有托管 API（`gradiated/linden-1`、TypeSafe Jev、OpenAI Decisions API）可直接调用，无需改动应用架构；若要自训，31B 基础模型 + 一天训练即可（作者明言"比想象的容易得多"）。主要成本是概念切换：从「prompt 工程」转为「问题 schema 设计」。

## 采用案例

- **linden-1（Gemma 4 31B 微调，一天训练）**：在 Decision Index 0.3 公开测试得 **71.3**（Jev 1.14 = 60.5，GPT-6 Luna = 47.3）；JevBench 92.2、When2Call 91.2、New Yorker caption contest 87.1
- **pplx-decider-v1.3（基于 Qwen 3.8 27B）**：OpenRouter 上使用最广的开放权重决策模型
- **OpenAI Decisions API**：「零输出 Token 的决策评分端点」，GPT-6 Luna 走此路径

## 风险/局限

- 决策模型无法生成文本，不适用于开放式任务；边界在「决策空间是否可预先枚举」
- 长输入反而不占优：linden-1 在 ~3,400 token 合同审阅时 248ms，慢于 Jev 1.14 的 172ms（短输入要读两遍求准）
- 「0 output tokens」严格说仍产出 1 个 token（prefill 的最后一步），计量口径需谨慎
- 小模型在重复性任务上更优 —— 但也意味着换任务就要重训，泛化边界窄

## 核心线索

- 模型卡：https://huggingface.co/gradiated/linden-1
- 首发来源：https://www.gradiated.com/library/train-your-own-decision-model/ （2026-12-21）
- 前序源流：https://typesafe.ai/blog/introducing-system-one-models-and-jev （Jev，约 13 周前）
- 用量证据：https://openrouter.ai/data/october-2026 （决策模型占 21% 请求）
- HN 讨论：https://www.gradiated.com/library/train-your-own-decision-model/（HN 163 points）
- 基准套件：https://github.com/apolinario/decision-index
- 当前状态：活跃，已有多家商业供给
