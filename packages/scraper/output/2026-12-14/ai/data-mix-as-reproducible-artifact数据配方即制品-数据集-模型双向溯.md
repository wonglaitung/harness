# Data-Mix-as-Reproducible-Artifact（数据配方即制品）

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | 把「开放」的计量对象从权重换成**数据配方**，并给出可执行形式：分阶段发布（预训练语料 / SFT 示例 / RL 的 prompt 集与环境）+ 每条数据集卡片声明「训练了哪些模型」，构成数据集↔模型双向溯源图。RL 阶段只发 prompt 与环境（因为 RL 的产出即数据本身）是个关键区分 |
| 采用广度 | ☆☆☆/5 | 两个**独立机构**给出了同一方向的度量：Artificial Analysis Openness Index（Nemotron 3 Nano/Super/Ultra 与 3.5 Super VL 均 83/100）与 Mozilla《State of Open Source AI》(2026-09) 横向审查 16 个开放模型、认定 Nemotron 是唯一放出训练数据的家族。72 个 HF 数据集为公开可核验物 |
| 时间新鲜 | ☆☆☆☆☆/5 | 2026-12-10 发布（Hugging Face Blog）；Nemotron 3 → 3.5 的开放数据实践本身亦在近月内成形 |
| 社区热度 | ☆☆☆/5 | HF 官方博客；Mozilla 报告与 Artificial Analysis 榜单形成独立背书，但未进入 HN 高分榜，缺少草根讨论热度 |
| **总体判断** | ✅ | **新范式（满足概念创新 + 采用广度 + 时间新鲜三点）** |

## 技术定义 (What)
把「训练配方」从论文附录里的百分比表格，升级为可下载、可被第三方复算的制品集合：发布的不只是权重，还有 SFT 示例集、RL 的 prompt 集与环境、以及各阶段的混合比例。配套一条硬约束——**每条数据集卡片必须写明它训练了哪些模型**，形成数据集↔模型的双向溯源图。

## 行业痛点 (Why)
「开放权重」长期只等于「权重开放」。Mozilla 2026-09 审查 16 个知名开放模型，**只有 Nemotron 一家放出任何训练数据**。研究者拿到权重却无法复现能力来源，也无法判断模型在哪个数据域上被过度强化。合成数据大规模渗透后，「这批数据是谁生成的、用来训谁」更完全不可追溯。

## 旧范式 vs 新范式
- **旧做法**：发权重 + 发技术报告；训练数据是商业机密。「开放」由厂商自我声明，无第三方可核验维度。
- **新做法**：按训练阶段分别发布数据；RL 阶段发布 prompt 集与环境而非答案（因为 RL 的产出就是数据本身）。同时接受两套外部标尺打分：Artificial Analysis Openness Index 与 Mozilla 横向审查。数据与模型互为索引，而非数据附属于模型卡片。

## 生产力影响 (How)
研究者与企业第一次能做「配方级」二次开发：不是微调一个黑盒，而是照抄某阶段的混合比例、替换其中一块数据重训。对合规场景尤其关键——能指认某项能力来自哪个数据子集，才谈得上责任归属与数据来源审计。使用方成本近乎为零（72 个数据集已公开）。

## 采用成本
- **发布方**：极高。需自建大规模合成数据生成管线 + 三层过滤验证，并承担「发布数据 = 暴露部分竞争壁垒」的代价。NVIDIA 的底气来自五年 260 亿美元的开放模型投入承诺。
- **使用方**：接近零。

## 采用案例
- **Nemotron 3 / 3.5 家族**：Nemotron-CC（9.1T tokens，来自 Common Crawl 过滤）、Nemotron-Pretraining-Code-v3（真实 GitHub + 合成代码）、CC-Math；3 Ultra 的 7 个公开 RL blend 约 338,000 prompts，其中约 1/4 训指令遵循，其余覆盖工具调用、软件工程、数学、代码。
- **NeMo Gym**：RL 训练环境作为可下载制品发布，使「环境」成为与权重同级的独立交付物。

## 风险/局限
- 发布的是「用于训练的**子集**」，不是完整数据；图像数据只放标注 + 源图指针，复现仍不完整。
- 合成数据由 DeepSeek / GLM / gpt-oss / Kimi / Mistral / phi-4 / Qwen 等第三方模型生成，存在「用对手模型造数据」的供应链依赖与许可证灰区。
- Openness Index 是评分而非审计；83/100 不代表可逐字节复现。
- 高强度数据开放可能反向压缩小厂的竞争空间，形成新的门槛。

## 核心线索
- 数据入口：https://huggingface.co/collections/nvidia/nemotron-pre-training-datasets
- 后训练集合：https://huggingface.co/collections/nvidia/nemotron-post-training-datasets
- 首发来源：https://huggingface.co/blog/nvidia/open-data-behind-nemotron-models
- 发布时间：2026-12-10
- 当前状态：活跃，承诺持续扩大开放范围
