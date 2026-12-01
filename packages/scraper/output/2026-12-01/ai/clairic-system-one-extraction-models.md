# Clairic System One Extraction Models

## 技术定义 (What)
Clairic 是 Cloudflare Workers AI 推出的「System One 抽取模型」——它不是 LLM，而是一次并行前向、输出恒为 0 个 token 的类型化抽取器。你给它一段非结构化输入（发票文本、图片）和一份 schema（字段名 + 类型 + 指令），它直接返回类型合法的值：抽取型（带字符 offset 的 span + confidence）、计算型（数字/日期/时长，遵守类型规则）、估计型（在你声明的上下界与步长上给出 median + 80% 区间 p10–p90）、预测型（时间序列逐步预测，每步带 80% 区间）。找不到答案时返回 null 并给出 p_null，而不是编造。

## 行业痛点 (Why)
当前大量结构化输出调用在反复打前沿 LLM 的同一批形状（发票总额是多少、什么时候到期、逾期几天、维修估价多少、未来 24 小时流量），这些问题的答案无法预先枚举，因此无法套用「决策模型」的概率框架；而用 LLM 做又有三个代价：按输出 token 计费、需要解析和校验字符串、以及可能产出错类型甚至幻觉的答案。

## 旧范式 vs 新范式
- **旧做法**：把结构化抽取当成 LLM 的一次生成任务：prompt 里塞 JSON schema，让模型逐 token 吐出 JSON，再在应用层做 parse + 类型校验 + 失败重试。慢（数秒）、贵（输出 token 计费）、且输出不保证类型合法。
- **新做法**：Schema 即输出契约 + 单次并行前向：schema 由输入侧传入并被计入 input_tokens，模型不生成任何 token（output_tokens: 0），输出空间是「连续但被你的 schema 类型化并限界」的，因此每个答案永远是声明类型的合法值或 null。计费只按输入，单次响应通常在 1 秒内。System One 家族由此分为两支：Clairic 抽取值（回归/抽取），Clef 做决策（分类），LLM 写与推理。

## 生产力影响 (How)
对文档处理类工作流是量级变化：单张发票示例 usage 为 input_tokens 655（state 61 + schema 472）、output_tokens 0、passes 3；定价 $0.10/M input tokens（促销价，2026-12-01 后 $0.24/M）。因不生成 token，延迟与成本都不随输出长度增长。置信度与 p_null 让「该不该信这一条」变成可编程判断，无需再做一层校验 LLM。

## 采用成本
低。托管调用（Workers AI binding / REST / curl），无需自部署；上手成本集中在「把业务字段写成好 schema」——类型、单位、decimals、instructions 的选择直接决定准确率。若要用开权重版本自行部署，需等权重发布并自备 GPU 服务（当前为 preview，Cloudflare 明示 AS IS 无 SLA）。

## 核心线索
- GitHub：https://developers.cloudflare.com/workers-ai/models/clairic/
- 来源：https://blog.cloudflare.com/clairic-extraction-model/
- 发布时间：2026-12-01
