# Olmicro (Ai2) — Checkpoint-Complete Open Model Suite（检查点完整的全开放模型族）

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | 把「共享配方 + 中间检查点」做成第一等发布物：5 个尺寸 × 3 阶段训练 × 1,707 个检查点全部公开（HF 每个 checkpoint 是一个 branch，训练侧 bucket 还带优化器状态）；架构上去掉位置编码，采用 80% Gated DeltaNet + 20% full-attention 的混合栈 |
| 采用广度 | ☆☆☆/5 | Ai2 官方发布，与 37 个开源 base 模型在同一 OlmoBaseEval 上对比，评估代码复用 olmo-eval，属 Beyond the Model 系列第一篇（共 4 篇） |
| 时间新鲜 | ☆☆☆☆☆/5 | 2026-11-30 发布（HF 官方博客 + Ai2 博客 + GitHub + HF collection 同日） |
| 社区热度 | ☆☆☆/5 | HF 官方博客头条 + 1697 检查点的可检索数据桶；HN 尚未形成高热度讨论 |
| **总体判断** | ✅ | **新范式（概念创新 + 时间新鲜 + 采用广度达标）** |

## 技术定义 (What)

Olmicro 是 Pythia 的现代继任者：五个 base 语言模型（275M / 450M / 810M / 1.4B / 2.7B）用**完全相同的三阶段配方**训练，并把整个训练过程开放出来。

- 阶段一预训练：423B → 5.07T tokens（随尺寸变化）；阶段二 mid-training 追加 100B 精选 token；阶段三长上下文扩展再 100B，达到 **64K 上下文**。
- 架构：80% 递归 **Gated DeltaNet** 层 + 20% 全注意力层（承接 Olmo Hybrid），并**取消位置编码**。
- 发布物：全部 5 个模型、**1,707 个中间检查点**（每 1,000 步存一次；小于 2.7B 的模型在长上下文阶段每 5,000 步）、训练数据、代码、评估结果（HF buckets）。
- 访问方式：`revision="stage1-step0100000"` 即可加载任意中间检查点；`main` 为长上下文扩展的最终检查点。

## 行业痛点 (Why)

小模型研究者缺的不是权重，而是**轨迹**：想知道「某能力在第几步出现」必须自己重训一遍；Pythia 曾是唯一广泛可用的此类套件，但已过时（MMLU 接近随机、上下文仅 2,048 token）。同时「开源」一词常只覆盖最终权重，训练配方与中间态仍是黑箱，导致可复现性无从谈起。

## 旧范式 vs 新范式

- **旧做法**：发布最终权重（有时加推理代码）；中间检查点属内部资产；能力涌现只能事后叙述，无法逐点查询。
- **新做法**：把「配方 + 检查点轨迹 + 数据 + 代码 + 评估桶」作为整体发布物。能力何时出现、能否从中间态续训、两种训练法从同一基准点比较——全部变成**可下载的数据**，而不是论文里的图。

## 生产力影响 (How)

1. **单机可复现**：275M 预训练在单台 8×B300 节点上约 1 天；2.7B 约需 16 台同规格节点一周。学术实验室首次能在「可想象」的算力预算内跑完整条配方。
2. **小规模实验可外推**：用四个较小模型拟合的趋势线预测 2.7B 在 OlmoBaseEval 的得分，误差 **0.3 分以内**——这让消融实验具备预测价值。
3. **效率而非蛮力**：2.7B 平均 56.5，接近 SmolLM3 3B 的 56.7，但训练 token 不到一半（5.27T vs 11.2T）；生成式 QA 簇 68.6，高于 SmolLM3 3B（67.8）与 Qwen2.5 3B（64.5）。
4. **长上下文**：在 32,768 token 上于 HELMET 与 RULER 优于多数同尺寸 base 模型，且混合架构降低了长输入的显存占用。

## 采用成本

- 推理：`pip install torch==2.11.0 transformers>=5.12,<5.16 flash-linear-attention==0.5.2`，`trust_remote_code=True` 即可；无 flash-linear-attention 会退到很慢的 PyTorch 路径。
- 训练/续训/转换：`uv sync` 建 `.venv`；FlashAttention 需按 GPU 代际单独装（A100 → FA2，H100 → 源码编译 FA3，B200/B300 → `flash-attn-4[cu13]==4.0.0b19` + `quack-kernels==0.5.3`）。
- 已知坑：vLLM 与 FlashAttention 4 的 `apache-tvm-ffi` 版本冲突不能共存；quack-kernels 新版会崩 FA4 反向；wandb 0.29+ 与 Olmo-core 2.6.0 在结尾报错；`uv sync` 会清除手动装的包，需 `--inexact`。

## 采用案例

- **能力涌现研究**：以 1,707 个检查点为横轴，定位「多选问答、数学、代码」分别在多大参数/多少 token 开始脱离随机水平（官方已给出：275M 就在多选上显著高于随机，而 Pythia 在数学与代码上接近 0）。
- **同起点比较训练法**：从同一 `stage<k>-step<7 位>` 分叉，比较两种 mid-training 策略，无需重跑预训练。
- **评测套件复用**：OlmoBaseEval 已随 Olmo 3 建立，Olmicro 与 37 个外部 base 模型同台，评估代码开源。

## 风险/局限

- **能力上限**：最大 2.7B，官方承认在偏重数学与代码的模型面前落后，需靠 post-training 补（文章称小模型 post-train 后数学可显著提升且算力需求不大）。
- **架构取舍未定论**：取消位置编码 + 高比例递归层是设计主张而非共识，需第三方复现验证长上下文退化边界。
- **规模仍是「小模型」**：不适合作为生产级通用模型，定位是研究底座。
- **1,707 个分支的仓库操作成本**：checkpoint 以 branch 形式存在，克隆需注意体积与浅克隆策略。

## 核心线索

- Ai2 博客：https://allenai.org/blog/olmicro
- GitHub：https://github.com/allenai/olmicro
- HF 模型集合：https://huggingface.co/collections/allenai/olmicro-6afa148b120d5e7cae0286e1
- 评估数据桶：https://huggingface.co/buckets/allenai/olmicro-evaluations
- 技术报告：https://allenai.org/papers/olmicro
- 首发来源：Hugging Face 官方博客（2026-11-30）+ HN 讨论
- 发布时间：2026-11-30
- 当前状态：活跃（Beyond the Model 系列第 1/4 篇）
