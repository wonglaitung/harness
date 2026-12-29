# LFM3-DFlash2 Drafters — Acceptance-Rate-Selection + Adaptive Draft Trees

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | 两个可迁移的新规则：①**检查点选择指标换成「4-bit 目标模型下的接受率」而非验证 loss**；②**草稿树形状由 drafter 置信度自适应**（自信→长单链；不确定→分叉） |
| 采用广度 | ☆☆☆/5 | Liquid AI 官方 drafter 家族（LFM3-1.7B-DFlash2 / LFM3-VL-2B-DFlash2），对接 llama.cpp Q4_0 QAD 与 Snapdragon NPU 4-bit 两种格式 |
| 时间新鲜 | ☆☆☆☆/5 | 2026-12-21 发布（HF 官方博客） |
| 社区热度 | ☆☆☆/5 | HF 官方博客，端侧推理社区关注度高；无独立 HN 读数 |
| **总体判断** | ⚠️→✅ | **新范式（弱）**（概念创新 + 时间新鲜 + 有发布方背书） |

## 技术定义 (What)
投机解码（speculative decoding）的端侧重做。338.8M 参数的草稿模型一次前向草拟 15 个后续 token（block size 16）；DFlash 一次草拟一整块而非逐个，DFlash2 每位置保留多个候选再用小 selector 选路径；本文再进一步——**把最可能的候选拼成一棵树**，每个节点按「从当前 token 出发的整条路径概率」打分，只保留高分路径。

目标模型一次前向校验整棵树：每个节点只 attend 提示 + 自己的祖先。采样模式下使用改良拒绝采样，**保证输出分布与单独跑目标模型完全一致** —— drafter 只改变 token 到达速度，不改变结果。

## 行业痛点 (Why)
端侧 4-bit 量化会把 BF16 下的验证 loss 与真实解码接受率脱钩：**用 loss 挑出的「最优」检查点，在 Q4_0 目标模型上可能接受率很差**。同时草稿模型在难预测位置盲目猜单链，浪费校验带宽。

## 旧范式 vs 新范式
- **旧做法**：用验证 loss 挑 drafter 检查点；草稿退化为固定长度的单链猜测
- **新做法**：**每一 epoch 后用 4-bit 目标模型实测接受率来挑检查点**；草稿结构交给置信度决定（长链 vs 分叉树）

## 生产力影响 (How)
Apple M5 Max 上 LFM3-1.7B 达 **1,353 tok/s（3.4×）**；Samsung Galaxy S26 Ultra 上 **178 tok/s（4.5×）**。且同一个 drafter 无需重训即可服务两种完全不同的 4-bit 格式（llama.cpp Q4_0 QAD 与 Snapdragon NPU 格式），因为它们都足够接近 BF16。

## 采用成本
使用侧零成本（权重即下）；复现侧需要「在 4-bit 目标上做接受率评估」的评测回路，属工程成本而非研究成本。

## 采用案例
- Apple M5 Max：3.4× 提速，同分布输出
- Samsung Galaxy S26 Ultra（NPU）：4.5× 提速，178 tok/s 端侧
- 单 drafter 跨 llama.cpp Q4_0 QAD 与 Snapdragon NPU 两种量化格式通吃，免重训

## 风险/局限
- 相对**草稿模型本身**的评测只在 4-bit 目标上成立；换量化格式/换 target 仍需重测接受率。
- 树校验需自定义 attention mask（节点只见祖先），对推理引擎的实现有要求。
- 提速是「同分布等质量」而非质量提升——不解决能力问题。

## 核心线索
- 博客：https://huggingface.co/blog/LiquidAI/lfm3-dflash2
- 权重集：LFM3-1.7B-DFlash2 / LFM3-VL-2B-DFlash2（LiquidAI 官方 collection）
- 前置工作：DFlash (arXiv 2602.06036)、DFlash2 (inco.ai)
- 发布时间：2026-12-21
- 当前状态：活跃（官方权重已上 Hub）
