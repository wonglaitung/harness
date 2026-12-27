# Superintelligence 1 — Block Attention Residuals (Block AttnRes)

## 技术定义 (What)
一个 72.9M 参数的极小型推理语言模型，核心创新是 **Block Attention Residuals (Block AttnRes)**：把 Transformer 里"残差相加"这一固定操作，换成在 5 个深度块之间用**可学习的深度维 softmax 注意力**来决定各块贡献。配合 NorMuon 优化器 + Polar Switch (PS2-55) 正交化 + Cautious Weight Decay，仅用 20B tokens 训练，就在 GSM8K 上超过 2400 倍大的 GPT-3 175B、LaMDA 137B 等模型。

## 行业痛点 (Why)
想推理能力就必须上大模型——端侧/离线场景永远只能拿到落后约 11 个月的"小号能力"；同时小模型研究缺少一个能证明"架构比参数量更重要"的干净实证对象。

## 旧范式 vs 新范式
- **旧做法**：小模型（<1B）只能跟着大模型的能力走，想拿到 GSM8K 级别的数学推理必须把参数堆到数十亿、数据堆到数万亿 tokens；残差连接是恒等相加，改进只能来自换注意力或加层数。小模型论文默认只跟同量级模型比分数。
- **新做法**：在 <100M 参数区间，**用架构创新而非堆参数/堆数据**换取推理能力：残差不再是恒等加法，而是学出来的深度路由；同时把"能打败多大的模型"作为公开可复算的对比表（明确标注被超越模型的参数量倍数与数据量倍数）。小模型的评价标准从"绝对分数"变成"参数效率倍数"。

## 生产力影响 (How)
端侧与离线推理门槛大幅下降：72.9M 模型可在笔记本/手机上跑真实推理，且有原生 KV-cache 支持 RL rollout。Block AttnRes 是一个**可直接移植的架构件**（替换残差相加即可试），不必重训整套模型——这对所有在做小模型蒸馏/端侧部署的团队都是低风险的增量实验。

## 采用成本
训练成本极低（20B tokens、72.9M 参数，单卡可复现）；架构改动集中在残差连接与优化器，迁移到自有小模型约 1–2 人日。Apache-2.0 权重已在 HF 公开。

## 核心线索
- GitHub：https://github.com/CyberTofue/Superintelligence-1
- 来源：https://news.ycombinator.com/item?id=Superintelligence-1 (HN 219 points, 2026-12-25)
- 发布时间：2026-12-27
