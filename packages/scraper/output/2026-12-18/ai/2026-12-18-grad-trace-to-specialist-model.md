# Grad（Gradiated）

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | 把**生产追踪（production traces）**立为训练输入的一等公民：`grad datasets import` 直接从 Langfuse / Braintrust / PostHog 拉线上数据 → `grad train --recipe` → `grad deploy`，把「一个任务一个 100M–27B 小模型」做成 CLI 流水线。`--plan` 先在花钱前输出学习率/数据量/成本预估，`--max-cost-usd` 把预算设成硬门。 |
| 采用广度 | ☆/5 | Beta；四语言 SDK（Python/TypeScript/Go/Rust）齐备但是自建生态；独立第三方采用未见。 |
| 时间新鲜 | ☆☆☆☆☆/5 | Show HN 于 2026-12-16～17（首发 < 1 周）。 |
| 社区热度 | ☆☆☆☆/5 | Show HN 231 points。 |
| **总体判断** | ✅ | **新范式（「微调」从研究工程变成生产数据管道的下游函数）** |

## 技术定义 (What)

`grad` 是一个开源 post-training stack：面向「用生产流量训一个只干好一件事的小模型」。它把四步封装成 CLI/SDK——（1）数据集接入（HF 数据集或 Langfuse/Braintrust/PostHog 线上集成）；（2）**先 plan 再 train** 的成本门控；（3）内置 SFT / RL 等 recipes；（4）部署为自身服务或导出 LoRA adapter 给 vLLM/SGLang。三种运行形态：`grad local`、自建 Kubernetes（Postgres + S3）、托管 Gradiated。

## 行业痛点 (Why)

「训小模型」在经济上一直被主张（小模型在合适上下文下比前沿模型便宜 100–1000×、延迟低），但落地路径破碎：线上数据在可观测平台里、训练脚本在另一台机器上、成本不可预测、部署又要重搭一套推理。结果是团队只在嘴上做「模型路由/安全检查/决策模型」，实际全靠 frontier API 付费。

## 旧范式 vs 新范式

- **旧做法**：把线上日志导出 → 清洗成 jsonl → 手写训练脚本（或外包给数据厂）→ 上传 adapter → 自己找推理服务 → 成本在跑完账单才知道。
- **新做法**：**trace 进、model 出**。`grad datasets import hf ...` / 直连可观测平台；`grad train --plan` 报价（示例：0.8B、2 epoch ≈ **$0.02**）；`--max-cost-usd` 硬封顶；`grad deploy` 或 `grad artifacts download` 接 vLLM。

## 生产力影响 (How)

1. **决策类模型变便宜到可随手做**：模型路由、安全分类器、decision model、embedding 全部可由自有流量派生。
2. **成本可前置**：`--plan` 在消耗额度前给出配置与预估，「预算超支」从事故变成参数错误。
3. **数据主权**：自建形态（Postgres + S3）保留数据与权重；导出的是标准 LoRA，可脱离平台迁移。
4. **可编排**：Python/TS/Go/Rust SDK，把训练放进 CI 或后台任务——训练从「一次性项目」变成「可重复作业」。

## 采用成本

- 时间：快速上手 ≈ 十分钟（`brew install` → `grad login` → import → plan → train）。
- 金钱：低门槛，示例训练约 $0.02 级别（免费额度内）；自建需 K8s + Postgres + S3。
- 学习曲线：低（SFT recipe 开箱）；RL / 自定义 recipe 需理解配方边界。
- Beta 风险：API、CLI flags、recipes 可能变动。

## 采用案例

- **官方 Yoda 示例**：HF 数据集 `gradiated/yoda` → Qwen3.5-0.8B SFT，2 epoch，`--max-cost-usd 1 --wait`，实时 loss 曲线。
- **导出接 vLLM**：`grad artifacts download --output ./yoda` → `vllm serve Qwen/Qwen3.5-0.8B --enable-lora --lora-modules yoda=./yoda`（验证了「不锁定推理栈」）。
- **集成路线**：Langfuse / Braintrust / PostHog 作为数据来源，说明目标用户是已有 LLM 可观测性的生产团队。

## 风险/局限

- **Beta 阶段**：接口不稳定；生产关键路径不宜押注。
- **概念非首创**：「trace → 小模型」的做法在平台侧已被各家（OpenAI distillation、AWS 等）覆盖，Grad 的创新在于**把它做成本地优先的开放管道**而非新算法。
- **数据质量依赖**：线上轨迹噪声大，recipes 若不做过滤/去重/难度分层，收益会低于宣称的 100–1000×。
- **规模上限**：README 明确面向 100M–27B，不解决更大模型的后训练需求。
- **商业化绑定**：默认体验指向 Gradiated 托管，自建路径需自行补运维。

## 核心线索

- GitHub：https://github.com/Gradiated/grad
- Show HN：https://news.ycombinator.com/item?id=50906026 （231 points）
- 发布时间：2026-12-16～17（Beta）
- 当前状态：活跃开发（Beta）
- 相关范式对照：**Telemetry-as-Training-Corpus**（可观测数据直接成为训练语料，中间不再有人工数据工程）
