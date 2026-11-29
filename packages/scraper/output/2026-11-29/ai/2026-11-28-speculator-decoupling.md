# Speculator Decoupling（投机解码草稿模型独立化为可替换的模型工件）

> 交叉信源：NVIDIA Nemotron 3.5 Parse（HF Blog 2026-11-26）+ Inkling 2 Mini / DFlash2 第三方草稿模型（HF `incoai/Inkling-2-Mini-DFlash2`，社区 vLLM 补丁实测 2026-11-27）
> 关键词：speculator / DFlash2 / DSpark / MTP / draft model as artifact

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆/5 | 把「投机解码草稿模型」从**烘焙进主干的一部分**，升格为**独立发布、可被第三方替换、可版本化对标的工件**。语言层面出现新词：NVIDIA 用 **speculator**（随 Parse 3.5 发布 DFlash2 speculator）；Inkling 生态里 DSpark 出厂、DFlash2 由 **incoai** 单独发在 Hub 上、由 **tonyd2wild** 单独发 vLLM 补丁接入。三方各发一件，主干权重不动。这不是新算法，是**分发边界重划** |
| 采用广度 | ☆☆☆/5 | 至少 2 个独立组织（NVIDIA、incoai）+ 2 个独立社区实现方（tonyd2wild 的 vLLM 补丁、knapcio 的 SGLang 配方、sxuff 的 INT8 draft 内核）在同一周沿同一接口工作；Mia 的 TensorFold 配方 11-24 起默认启 DFlash2 |
| 时间新鲜 | ☆☆☆☆/5 | 2026-11-24 至 2026-11-27 集中出现（DFlash2 默认启用 → vLLM 补丁 → 实测 101 tok/s 报告） |
| 社区热度 | ☆☆☆/5 | Show HN「Getting 101 tok/s from Inkling 2 Mini in vLLM on one GB10」62 分；但技术证据密度高（逐内核耗时归因），属小而硬的信号 |
| **总体判断** | ✅ | **新范式（推理分发层）**：跨组织出现同一接口约定，且已产生可对比的第三方工件 |

## 技术定义 (What)

投机解码需要一个小草稿模型先行猜 N 个 token，主干再一次校验。旧结构里草稿模型与主干的兼容性是**私有耦合**（同一团队、同一 checkpoint 目录、同一份定制 fork）。新结构把它拆成三层各自可替换：

1. **主干**：Inkling 2 Mini（131,072 上下文，128 专家/层、每 token 用 8 个）或 Nemotron 3.5 Parse（NaViT 动态矩形输入 + GQA-8 + 内置 **MTP 单 token 前瞻**）。
2. **speculator / draft 模型**：独立 UA 工件。Inkling 出厂带 DSpark，DFlash2 由 incoai 单独发布并直接替换；Parse 3.5 把 DFlash2 speculator 作为发布物之一。
3. **接入层**：vLLM 补丁 / SGLang 配方 / TensorFold 移植——由**与主干团队无关的人**编写并公开。

于是「推理速度」不再只由模型决定，而由**主干 × speculator × 引擎补丁**这个三元组决定，且三元组可在权重不变的前提下重配。

## 行业痛点 (Why)

投机解码是单请求延迟最有效的杠杆之一，但它此前是**模型厂商的内政**：草稿模型不单独发布、不保证跨引擎可用、换引擎即失效。用户拿到「快模型」只能接受出厂配置——明明一次采样即可知道换个草稿模型能不能再快 20%，却因为耦合做不了实验。

## 旧范式 vs 新范式

- **旧做法**：草稿模型 = 主干的私有附件；提速靠重训主干或用更小主干；换引擎 = 丢投机解码；性能数字无法跨机器对标（只有 tok/s，无内核归因）。
- **新做法**：草稿模型 = **可发布的独立工件**，第三方可造、可换、可打补丁接入；提速靠「换 speculator + 打补丁」而非改权重。实测路径：DFlash2 替换 DSpark 后，单请求从 61.4 → 88.2 tok/s（tonyd2wild 基准），同一补丁在本机 90.3 tok/s，四并发聚合 195.7 tok/s，32K 提示首 token 9.7 秒——**模型权重一个字节没改**。

## 生产力影响 (How)

- 让「推理速度」变成**可组合、可 A/B 的配置项**：同一台 GB10 上，五个改动分别记在不同 owner 名下（编译停顿修复 67–90%、INT8 draft 副本 +4.3–4.9%、概率化 draft 宽度、DFlash2 + 补丁），形成一张**带署名的优化账本**，后来者可以直接挑件复现，而不是从零调参。
- 小团队/个人可以靠「只造一个 speculator」进入推理优化赛道，不必训练主干——门槛从 GPU 月降到「一个对齐的草稿模型 + 一份补丁」。
- 对评测的含义：tok/s 数字必须附「主干 × speculator × 引擎 × 补丁集」四元标签，否则不可比（本报告里 knapcio/SGLang 112.0 > TensorFold 105.5 > vLLM 90.3 就是引擎差异，而非模型差异）。

## 采用成本

- 造 speculator：中高（需训练一个与主干对齐的小模型，但规模远小于主干）。
- 用 speculator：低。替换 HF 工件 + 应用公开补丁，speculator 与主干共用同一份 KV cache 预算（本机配置下 Inkling 占 36% 显存，仍可与 Qwen3.8-27B 共驻）。
- 维护：中。补丁跟引擎版本走（vLLM PR #69288 以 overlay 方式挂载 patched file 才能用），属「补丁栈而非分叉」形态。

## 采用案例

- **NVIDIA Nemotron 3.5 Parse**：SFT→GRPO 后，随模型发布 DFlash2 speculator + 三个合成数据集（Synthetic Charts V1 998 万、Synthetic Tables V1 100 万、OCR Multilingual v2 790 万），把 speculator 当发布物的一等成员。
- **Inkling 2 Mini 生态**：incoai 发布 DFlash2；tonyd2wild 发 vLLM 补丁 + TensorFold 移植；sxuff 贡献 INT8 draft 权重副本与 INT8 matvec 内核；knapcio 发 SGLang 配方；Mia 的配方 11-24 起默认启用 DFlash2。
- **实测**：单请求 101 tok/s，四并发 195.7 tok/s，32K 首 token 9.7s。

## 风险/局限

- 补丁层脆弱：非上游 PR 的 overlay 补丁随引擎升级即碎，长期需上游化（#69288 仍 open）。
- 收益强依赖负载：同一改动在「推理提示」上快 24–26%，在「散文提示」上**完全持平**；单请求最优配置在四并发场景反而落后（163.8 vs 180.4）。
- speculator 与主干版本强绑定，跨主干不可复用——「独立工件」不等于「通用工件」。
- 目前证据集中在单一硬件（GB10/DGX Spark 级），未验证在数据中心卡与多卡 TP 下的可迁移性。

## 核心线索

- Nemotron 3.5 Parse + DFlash2 speculator：https://huggingface.co/blog/nvidia/building-on-nemotron-35-parse-open-data-fine-tunin
- Inkling 2 Mini on GB10 调优全记录：https://runtimenotes.com/blog/getting-101-tok-s-from-inkling-2-mini-in-vllm-on-one-gb10/
- DFlash2 工件：https://huggingface.co/incoai/Inkling-2-Mini-DFlash2
- 发布时间：2026-11-24 ~ 2026-11-27
- 当前状态：试验中（社区补丁驱动，未上游化）
