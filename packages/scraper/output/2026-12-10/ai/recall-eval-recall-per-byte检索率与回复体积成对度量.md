# recall-eval — Recall-per-Byte（检索率与回复体积成对度量）

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | 首次把「median reply size」设为一等输出，与 found@8 强制并列披露，使「靠灌全文刷召回」的作弊路径失效；问题措辞强制与答案不共享任何 4 词/6 字连续片段 |
| 采用广度 | ☆☆/5 | Hugging Face 官方数据集，已覆盖 6 个会话来源（funes-memory / thomasmustier-pi / SWE-chat / pi-web / ShareGPT 双语对照），作为 funes 记忆工具的官方评测底座 |
| 时间新鲜 | ☆☆☆☆/5 | 2026-12-09 发布，< 1 周 |
| 社区热度 | ☆☆/5 | HF 官方博客 + Hub 数据集，尚无 HN 独立讨论 |
| **总体判断** | ✅ | **新范式（评估单元层面）** |

## 技术定义 (What)

一个用于评测「Agent 记忆工具」的数据集 + 打分器。语料不是聊天记录，而是真实编码 Agent 的会话轨迹（Claude Code / Codex / pi / OpenCode / Cursor），676 个问题分布在 6 个集合、3 种语言中。答案定位到具体 message id，评分同时输出召回与回复体积。

## 行业痛点 (Why)

- 记忆工具之间无法横向对比：LongMemEval 是聊天历史，而编码 Agent 的会话主体是工具调用与工具结果。
- 召回率单独存在时**可作弊**：把整段轨迹倒进上下文，found@8 必然接近满分。
- 记忆层的价值长期停留在体感与厂商自述层面。

## 旧范式 vs 新范式

- **旧做法**：用聊天数据集测记忆；「是否找到答案」即成功；体积不管。
- **新做法**：真实 Agent 轨迹 + message 级 gold + 防泄漏措辞约束；**召回率必须与中位数回复体积成对公布**。

## 生产力影响 (How)

- 把「记忆层该不该上」变成可复算问题：baseline（funes 1.14.0）在 `thomasmustier-pi-sessions` 上 hit@1=38、hit@5=79、found@8=87、MRR=0.543，回复体积中位数 15,656 字符。
- 问题按 `decision` / `investigation` / `verdict` 分类，能看出工具在哪类记忆上弱（本例 verdict 类仅 6 题但 MRR 0.750，investigation 类 MRR 0.496 最弱）。
- `score.py` 只用 Python 标准库，任何人可一条命令复现。

## 采用成本

四步走：ingest 指定轨迹 → 逐字提问一次 → 把命中映射成 JSONL（含 chars 字段）→ `score.py` 打分。零训练、零厂商配合、音频级成本。

## 采用案例

- **funes**（HF 自家 Agent 记忆工具）：以本基准驱动迭代，公开 1.14.0 的全量命中文件。
- **sharegpt 双语对照组**：同一批 2000 段编程聊天 + 中英各 100 问，作为「无工具调用」的干净控制组，用于隔离工具轨迹本身带来的难度。

## 风险/局限

- 语料集中在 4 个真实来源 + 1 个聊天对照，覆盖面仍偏编码场景；非编码 Agent（客服、研究、运维）尚无对应集。
- 「回复体积」只计字符数，不计 token 计费差异或位置效应（放在上下文前段 vs 后段）。
- 基准只测**检索**，不测「检索到之后能否正确使用」。

## 核心线索

- 博客：https://huggingface.co/blog/recall-eval
- 数据集：https://huggingface.co/datasets/huggingface/recall-eval
- 发布时间：2026-12-09
- 当前状态：活跃（HF 官方维护）
