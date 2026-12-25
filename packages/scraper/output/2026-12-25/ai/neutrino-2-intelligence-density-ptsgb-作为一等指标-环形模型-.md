# Neutrino-2 — Intelligence Density（智能密度）作为一等指标

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | 明确立「Intelligence Density (MMLU-Pro + GPQA-Diamond points per GB)」为模型对比主轴；提出 Fermion-KV 压缩；把「环形（looped）模型是最难压缩的类型」立为独立问题 |
| 采用广度 | ☆☆/5 | 基于 Thinking Machines 的 Inkling-2-Mini；对比表覆盖 Majorana-1 / Bonsai 2.5 / LookAtMyQuant / Loyal / Unsloth 等 9 个同赛道模型族，但尚无第三方集成证据 |
| 时间新鲜 | ☆☆☆☆☆/5 | 发布 2026-12-23（<6 个月） |
| 社区热度 | ☆☆☆☆/5 | HN 713 points |
| **总体判断** | ✅ | **新范式（观察中）** |

## 技术定义 (What)

26.4B 参数的**环形（looped）推理模型**压缩到 **4.8 GB**，是 16-bit 权重的 1/11。
- 保留完整推理循环（looped core 反复执行，误差会自乘，因此不能用标准低比特套路）
- 9 个基准保留官方 19.5 GB 版本的 **98.8%** 平均分；MATH-500 持平，HumanEval+ / BFCL / MGSM **反超**
- 无风扇 16GB MacBook Air：102.1 tok/s 持续；H100：2,073 tok/s
- **Fermion-KV**：131K 满上下文仅占 6.3 GB RAM

## 行业痛点 (Why)

前沿推理模型的实际可用性被**显存/磁盘**而非能力卡死。社区量化方案在 4-bit/8-bit 处「卡在 7–9 GB 且仍掉点」，尤其环形架构的误差会沿长推理链复利式放大。现有评测只看 perplexity，掩盖了压缩模型的真实崩溃形态（证明中途循环、JSON 断裂、非英语崩塌）。

## 旧范式 vs 新范式

- **旧做法**：用「参数量」和「benchmark 得分」两张表分别比较模型；量化以 perplexity/位宽为目标；压缩评测只报平均分
- **新做法**：用 **pts/GB** 单一指标排序（Neutrino-2 = 16.8，官方 = 4.3，Mistral-Large-3 675B = 0.1）；以「保留率 + 是否出现 repetition loop」为压缩质量判据（11,689 条 prompt 零循环）

## 生产力影响 (How)

- 一台无风扇笔记本即可跑前沿级推理，**本地够用阈值被压到 4.8 GB**
- 报告密度指标后，读者可直接判断「值不值得为这 XX% 精度多花 100× 内存」
- 对边缘部署/离线 Agent/隐私推理是成本数量级下降

## 采用成本

低。开放权重可直接下载；llama.cpp 类引擎可跑。学习成本在理解「密度」口径与 KV 压缩配置。

## 采用案例

- 官方对标：675B Mistral-Large-3（非推理）/ 119B Mistral-Small-4 / Qwen4-35B / Nemotron-3.5 30B / Gemma 4 26B 全部被 4.8 GB 模型追平或超越
- 无 GPU 场景：纯 CPU 核 17.3 tok/s，仍快于 Bonsai 2.5 27B 的 GPU 成绩

## 风险/局限

- GPQA-Diamond 掉点最多（92.03% 保留率）——最难推理任务仍受损
- 「pts/GB」是否应把速度、上下文、工具调用成功率一并入表，作者未定
- 属单方自报评测，缺第三方复现

## 核心线索

- 来源：https://www.fermionresearch.com/research/neutrino-2/
- 发布时间：2026-12-23
- 社区证据：HN 713 points
- 当前状态：活跃（新发布）
- 基线模型：https://huggingface.co/thinkingmachines/Inkling-2-Mini
