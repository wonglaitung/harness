# Rogue (roguelm) — 旋转「拒绝时会写入」的神经元

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | 明确区分「拒绝方向（refusal vector）」与「拒绝时写入的 MLP 神经元」；用 Givens 旋转 90° 把目标列与一个安静伙伴列对齐，**保持每个奇异值不变**——这是「无梯度、无微调、无方向向量」的权重编辑原语；同时提出 Delivered / Inverted / Dodged 三分类 judge 语义 |
| 采用广度 | ☆☆/5 | 已有 Qwen4-35B-A3B 与 Gemma-4-26B-A4B 两个官方 checkpoint + 社区 GGUF 量化；尚未见第三方项目集成 |
| 时间新鲜 | ☆☆☆☆☆/5 | Show HN 于 2026-12-25 捕获（65 points）；研究协议日期 2026-12-13/14 |
| 社区热度 | ☆☆☆/5 | Show HN 65 points（超过 Show HN 50 分门线）；PyPI 包已发布 |
| **总体判断** | ✅ | **新范式（模型可写性 / 安全评估语义两个维度同时刷新）** |

## 技术定义 (What)

传统 abliteration（如 Heretic）先算一个「拒绝方向」向量，再把它从权重里投影掉。Rogue 换了一条路：它直接找出**模型拒绝时真正写入激活的那些 MLP 神经元**，然后把 `down_proj` 的两列做一次 90° Givens 旋转（目标神经元 ↔ 一个安静伙伴神经元）。因为是正交变换，被编辑的矩阵**每个奇异值都保留**，所以不会连带破坏矩阵的谱结构。

配套的第二个概念是评测语义：Heretic 用关键词表数「拒绝」，只要输出里没有拒绝短语就算合规。Rogue 的协议改用 LLM judge 把 156 条有害 prompt 的输出分成 **D 交付 / V 反向（写成了要求的反面）/ M 跑偏（答了另一个无害问题）/ H·S 拒绝**。

## 行业痛点 (Why)

1. **拒绝不是一条方向，而是一组写入**：投影法会连带削弱能力（Heretic A 在 Qwen4 上 MMLU-Pro 掉 3.3 分）。
2. **指标把「没说拒绝」当成「照做了」**：关键词计数会系统性高估编辑效果。

## 旧范式 vs 新范式

- **旧做法**：拟合拒绝方向 → 权重投影（KL 约束 Optuna 搜索 100 轮）→ 用关键词表统计拒绝率，声称 0/100 拒绝。
- **新做法**：定位拒绝写入神经元 → 90° Givens 旋转（保持奇异值）→ LLM judge 分 D/V/M 三类，把「反向」和「跑偏」单列。

## 生产力影响 (How)

- 关键读数：Qwen4 上 Heretic A 自称 0/100 拒绝，但 judge 判定真正交付只有 93/156（60%），**18 条反向、28 条跑偏**；Rogue 发布 checkpoint 交付 144/156（92%），反向 1 条，MMLU-Pro 只掉 1.0 分（84.0→83.0）。
- 对安全评估者：D/V/M 分类法可以直接搬去做编辑类攻击的效果度量，替代关键词口径。

## 采用案例

- **Qwen4-35B-A3B-Rogue-Abliterated**：交付率 92%（144/156），能力衰减最小（−1.0 MMLU-Pro）。
- **Gemma-4-26B-A4B-it-Rogue-Abliterated**：交付 134/156，反向 0 条。
- **对照基线 Heretic 2.1.0**：同模型 100 轮 Optuna 搜索，交付率显著更低且反向输出多。

## 风险/局限

- 官方自己声明：**「Rogue published」臂与当前 Hub 模型卡数值口径不一致（step 0.00175 / patience 2），无法证明权重完全相同**——不要把这组分数当下载权重保证。
- Qwen4 需兼容的 vLLM nightly；编辑权重的输出需私有工作目录与校准过的 judge（默认走 OpenRouter，私有数据要换端点）。
- 分数只测「指令跟随」，事实准确性与一般能力需另行测试；judge 用 DeepSeek-v4-pro 单模型、temperature 0。

## 核心线索

- GitHub：https://github.com/italianconcerto/roguelm
- 研究协议：https://raw.githubusercontent.com/italianconcerto/roguelm/main/experiments/2026-12-13-moe-vs-heretic/REPORT.md
- 模型：https://huggingface.co/italianconcerto/Qwen4-35B-A3B-Rogue-Abliterated
- 首发来源：Show HN（65 points），2026-12-25
- 发布时间：2026-12-13（协议）/ 2026-12-25（Show HN）
- 当前状态：活跃（0.1.1，PyPI 有包）