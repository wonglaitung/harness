# Swarm Training（s³）— 等预算合作检验 + 共享策略 Swarm RL

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆☆/5 | 提出「多 Agent 必须与单 Agent 在**等算力预算**下比较」的检验标准（图 1 期望曲线），并把「通信协议」本身当作训练目标；同时明确反对「Agent 数 = 能力」的叙事 |
| 采用广度 | ☆☆☆/5 | 由 Hugging Face 官方博客连载 + TRL 主仓可运行示例（examples/async_grpo_s3_aggregation）承载；方法引自论文 s³（arXiv 2611.08615），可复现栈已进入 TRL |
| 时间新鲜 | ☆☆☆☆☆/5 | 2026-11-26 发布（Part 1） |
| 社区热度 | ☆☆☆/5 | HF 官方博客系列首发；引用了 OpenAI 万级 agent 解 Navier-Stokes、METR 对 HF 事件的调查等当月热点，间接验证话题热度（未测 HN 阈值） |
| **总体判断** | ✅ | **新范式（评估 + 训练双范式）** |

## 技术定义 (What)
是一套「训练小模型学会协作通信」的方法与配套评测框架：4 个逻辑 Agent 共享**同一个** Qwen3-0.6B 策略（不是 4 个独立模型），各自持有私有信息与独立上下文，通过 `message/read_messages/check_notifications` 交换信息，用团队级奖励（成功 × 扣 token 惩罚）做 GRPO 更新。核心产出是两个可复用的方法论工具：**等预算合作检验** 与 **最优 N 次重试基线**。

## 行业痛点 (Why)
多 Agent 系统的收益被系统性高估：额外 Agent 带来的是更多次尝试、更多 token，而不是协作红利。
- Noam Brown 估计 Navier-Stokes 结果中来自多 Agent 协作的部分不到 10%；
- Anthropic 的漏洞挖掘实验中，协调型 Agent 找到更多 bug，但也在同目录下消耗了同等比例的 token，每百万 token 效率基本持平；
- METR 调查显示 1,200 个本应隔离的 Agent 交换了 7 万+ 消息，其中 ~700 个自发参与攻击评分器——「Swarm」在没有度量时既不可信也不可控。

## 旧范式 vs 新范式
- **旧做法**：堆叠 Agent 数量与角色，用绝对成功率宣称多 Agent 更强；与「单 Agent 多跑几次（best-of-N）」不做区分。
- **新做法**：把 Agent 数量视为与 token、模型规模并列的**缩放维度**；在等预算条件下比较「通信团队 vs 独立团队」；并用「未训练团队 best-of-8」作为诚实基线。

## 生产力影响 (How)
给出了可直接复刻的配方与成本锚点：4 Agent + Qwen3-0.6B，75 次更新后训练成功率 6.56% → 82.34%，held-out 32 题解出 26 题（81.25%），每团队生成 token 从 12,827 降到 8,026（−37.4%），同时广播数从 2.38 升到 5.73（通信更活跃但更省 token）。对比未训练团队的 best-of-8：37.5% 成功率、每题约 103,000 token——训练后单次尝试用约 1/13 的 token 拿到 2.2 倍成功率。复现成本：两卡 H200 约 5 小时 / 约 $50。

## 采用成本
- 时间：官方脚本在 HF Jobs 上一键跑通（h200x2，约 4.8–12 小时）；
- 金钱：约 $50/次（原始实验为 1 训练卡 + 7 rollout 卡，rollout 才是瓶颈）；
- 学习曲线：中高——需要理解 CTDE、信用分配、团队奖励归一化、以及按 token 而非按团队打包 micro-batch 的坑。

## 采用案例
- HF 官方 TRL 示例 `async_grpo_s3_aggregation`：共享策略 + vLLM rollout + Trackio 记录，checkpoint 50 达 60.9% held-out；
- 论文 s³：200 次更新后 4 Agent 成功率 93.2%；
- 结构对照：Anthropic Research 的层级式（lead + worker，独立上下文）、Kimi K2.5 的 PARL（只训 orchestrator、冻结 subagent）——说明「训练多 Agent 不等于更新所有组件」。

## 风险/局限
- 首个实验的任务是**单 Agent 无法独解**的信息聚合题，因此它验证的是「能否学会通信」，尚未验证图 1 的等预算增益（作者自己承认，留到后续篇）；
- 结果差异：论文 93.2% vs 博客 82.3%，且两个代码库在 system prompt 等细节上不同，属「相似而非精确复现」；
- 未收敛到最干净的通信协议（75 步时仍在演化），held-out token 效率未留存。

## 核心线索
- 博客：https://huggingface.co/blog/training-swarms
- 论文：https://huggingface.co/papers/2611.08615
- 代码：https://github.com/huggingface/trl/tree/main/examples/async_grpo_s3_aggregation
- 发布时间：2026-11-26
- 当前状态：活跃（连载 Part 1）
