# Universal Brain Model (Meta / FAIR) — 一个编码器，五种脑成像设备

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | 明确术语：**"One foundation model for EEG, MEG, iEEG, fMRI and fNIRS"**；核心结构创新是「模态=输入投影层插槽，编码器共享」。同时贡献 **NeuralBench**（74 任务 / 60 模型 / 按设备分组）——把「跨设备可比」变成可计算的东西 |
| 采用广度 | ☆☆☆/5 | 权重已在 HF 发布（universal-brain-xtiny/tiny/small/base 四档），NeuralBench 挂在 facebookresearch/neuroai 仓库下作为公共基准；但发布仅数日，尚无第三方模型接入 NeuralBench |
| 时间新鲜 | ☆☆☆☆☆/5 | 仓库自述为 **v0.1 checkpoints**，HN 上榜于 2026-12；距今 < 1 月 |
| 社区热度 | ☆☆☆☆/5 | Hacker News **226 points**；有 demo（aidemos.atmeta.com/universal-brain/）、论文 PDF、HF 权重、Colab 教程四件套齐全 |
| **总体判断** | ✅ | **新范式**（模态统一 + 统一基准双贡献） |

## 技术定义 (What)

- **一个编码器**：Transformer，12 层 / width 768（base 版，85M 参数；含输入投影 130M）
- **五个入口**：EEG、MEG、iEEG、fMRI、fNIRS 各自一个输入投影层，之后汇入同一编码器
- **预训练**：113k 小时记录；双目标 = 掩码脑信号重建 + 刺激预测（文本/语音/图像/视频）
- **规模梯队**：xtiny 1.6M → tiny 5.3M → small 21M → base 85M → large 308M（coming soon）
- **评测**：NeuralBench，74 任务、60 模型，按设备分组，指标是「相对该任务最佳模型的得分」

## 行业痛点 (Why)

神经 AI 的碎片化是结构性的：设备不同（时间分辨率从 fMRI 的秒级到 MEG 的毫秒级）、通道定义不同、数据集规模差几个数量级。结果每个子领域各自炼模型，谁也不服谁——而排行榜也没有共同分母。这跟 NLP 在「一个 Transformer + 统一 benchmark」之前的状态高度相似。

## 旧范式 vs 新范式

| | 旧 | 新 |
|---|---|---|
| 模型 | 一种设备一个专用模型 | 一种编码器 + 可插拔输入投影层 |
| 表征 | 无法跨模态迁移 | 共享表征，iEEG 上学到的东西对 EEG 有潜在价值 |
| 评测 | 各论文自定义任务/切分 | NeuralBench 74 任务，按设备分组的归一化得分 |
| 门槛 | GPU 集群 + 私有数据 | CPU 上几分钟跑通 tutorial |

## 生产力影响 (How)

1. **最低门槛的脑信号解码**：`eeg_meg_decoding.ipynb` 用 MNE 公开样本（1.6GB）做 4 类刺激解码；`ieeg_decoding.ipynb` 用单个病人的 33MB ECoG 预测握力；`fnirs_decoding.ipynb` 用 170MB 数据判断年龄组。全部 CPU 可跑。
2. **跨被试/跨设备迁移**：fNIRS 教程就是「用其他 dyad 训练的模型」判断新被试的年龄段——这是旧范式下最难做的实验设置。
3. **给领域一个共同分母**：NeuralBench 的「相对最佳模型」归一化方式，使不同论文的模型第一次可以同表比较。

## 采用成本

- 学习成本：低（有 4 个 Colab，几分钟级）
- 授权成本：**高** —— 权重 CC BY-NC 4.0，禁止商用。任何 BCI 产品化路径需另谈授权
- 数据成本：教程数据开源；自有数据仍需 IRB/伦理审批

## 采用案例

- **学术基线**：直接拿 v0.1 checkpoint 当新方法的下界基线，比自建 CNN 更有说服力
- **小设备端推理**：xtiny(1.6M) 可嵌入可穿戴 EEG 设备的固件级推理预算
- **跨模态预训练起点**：在自己稀缺的 iEEG 数据上，从 base 权重微调而非从零训练

## 风险/局限

- 官方自述 v0.1 **只用了预训练研究的一个子集**，更新 checkpoint 与 large 版尚未发布 → 当前数字不是最终能力
- 权重 **CC BY-NC 4.0**，商业应用被卡死
- 「跨设备统一」的收益在论文中体现为各设备均第一，但尚无第三方复现
- 脑数据的伦理与隐私约束比 NLP 严格得多，共享权重≠共享数据合法性

## 核心线索

- GitHub：https://github.com/facebookresearch/universal-brain
- Demo：https://aidemos.atmeta.com/universal-brain/
- 权重：https://huggingface.co/facebook/universal-brain-base
- 基准：https://github.com/facebookresearch/neuroai/tree/main/neuralbench-repo
- 首发来源：HN 226 points（2026-12）
- 当前状态：v0.1 checkpoint 已发布，large 版待发
