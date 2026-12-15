# Grad — Trace-to-Specialist-Model / Recipe-as-Post-Training-Contract

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | 把**生产轨迹（Langfuse / LangSmith / Braintrust / PostHog）直接作为训练数据源**，用 `--plan` 做**成本可预算的后训练**（先出价再跑），并把「Recipe」立为**可被 Agent 编写/选择的训练配置契约**（原文明确「everything is configurable by you or by an agent」） |
| 采用广度 | ☆☆☆/5 | Show HN 214 points；SDK 四语言（Python/TypeScript/Go/Rust）；支持本地 `grad local up`、K8s 自托管、托管三条路径；已对接 Langfuse、Braintrust、LangSmith、PostHog 四个轨迹源 |
| 时间新鲜 | ☆☆☆☆☆/5 | 2026-12-15 Show HN 发布（beta） |
| 社区热度 | ☆☆☆☆/5 | Show HN 214 points |
| **总体判断** | ✅ | **新范式（轨迹→专用模型的后训练基础设施化）** |

## 技术定义 (What)

`grad` 是开源的**后训练栈**：把「生产里已经跑过的 prompt/score 轨迹」变成 100M–27B 的专用小模型，用于模型路由、安全分类器、决策模型、embeddings 这类「前端模型跑一次不划算」的场景。

三个关键工程定义：

1. **Recipe（配方）= 后训练契约**：`RouterRecipe`（从 prompts+scores 或 Judge 训练「择优最便宜模型」）、`DecisionModelRecipe`（SystemOne 结构化问答的校准输出）、`SFTRecipe`（LoRA）、以及即将到来的 DPO / GRPO / **CartridgeRecipe（用 PrefixKV cartridge 替代长 system prompt）** / Embedding / Distill。
2. **`--plan` 预算先于训练**：跑之前给出学习率、数据量、**预估成本**；`--max-cost-usd` 在训练中硬性封顶（示例：0.8B Qwen 3.5 SFT 约 $0.02）。
3. **Trainer API 拆解**：数据加载 + 训练循环在本地/自家算力，`forward_backward` 的权重更新在云 GPU —— 无需自建训练基建即可写自定义训练循环；`trainer.export()` 导出 LoRA 制品，或 `artifacts download` 后用 vLLM/SGLang 自服务。

## 行业痛点 (Why)

1. **前端模型做粗活太贵**：路由、安全分类、结构化判定这类高频判定用前沿模型跑，成本 and 延迟都不可接受（作者称 100–1000× 差距）。
2. **有轨迹但没法用**：团队的生产数据散落在 Langfuse/Braintrust/PostHog 里，缺「从 trace 到可用小模型」的直通车。
3. **后训练门槛**：要训一个 LoRA 就得处理训练框架、算力调度、成本不可知；`--plan` 把「先报价再开跑」做成默认动作。
4. **Agent 无法参与调参**：以往 recipe 是硬编码脚本，而这里 recipe 是**结构化契约**，人和 Agent 都能读写。

## 旧范式 vs 新范式

- **旧做法**：要么全部用前沿模型（贵、慢），要么手写训练脚本 + 自建算力 + 事后才知道花了多少钱。
- **新做法**：`grad datasets import hf|langfuse|braintrust|posthog` → `grad train --plan` 看报价 → `--max-cost-usd` 封顶训练 → `grad deploy` 或导出 LoRA 自服务。轨迹直接是资产，成本提前可见，Agent 可参与配置。

## 生产力影响 (How)

- 把「要不要训一个专用小模型」的决策成本降到**一次 `--plan` 调用**（示例报价 $0.02 级别）。
- 训练循环与权重更新解耦 → 没有 GPU 集群也能写自定义 RL/训练逻辑。
- 四语言 SDK 意味着训练可以进 CI/后台 job，而不是一次性 notebook。
- `RouterRecipe` 直接输出「择优最便宜模型」的路由器，把路由成本本身变成可训练对象。

## 采用成本

- 试用成本极低：`brew install gradiated/tap/grad` + `grad login` + 免费额度即可跑完 quickstart。
- 自托管需 Postgres + S3 + Redis，或 K8s。
- 学习曲线主要在 recipe 语义与 Trainer API 的损失/优化器抽象。

## 采用案例

- **quickstart 走通路径**：Yoda 数据集 → Qwen 3.5-0.8B SFT → 导出 LoRA → `vllm serve --enable-lora` 自服务。
- **Router / DecisionModel**：文档化 recipe，直接 `grad deploy` 就绪，用于路由与结构化判定。
- **Haystack 式集成面**：Langfuse、LangSmith、Braintrust、PostHog 作为 live trace 源。

## 风险/局限

- **Beta**：API、CLI flags、recipe 会在版本间变化。
- 阵营化风险：托管路径绑定 Gradiated 平台（虽然可自托管 + 导出 LoRA + 自己用 vLLM 服务）。
- 「小模型胜过前沿模型」的前提成立范围是**窄任务**；原文明确限定在 router/safety classifier/decision model/embedding 这类场景。
- 多条关键 recipe（DPO/GRPO/Cartridge/Embedding/Distill）仍是 coming soon。

## 核心线索

- GitHub：https://github.com/Gradiated/grad
- Show HN 214 points（2026-12-15）
- 文档：https://gradiated.com/docs/training/
- 许可证：MIT / 状态：Beta，活跃开发
