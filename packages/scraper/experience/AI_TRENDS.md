# AI 趋势经验总结（2026-12-30）

- 本体：AI 行业趋势经验本体 v1
- 当前窗口：14 天（90 篇报告，新范式 70 篇）
- 上一窗口：14 天（137 篇报告，新范式 60 篇）
- 口径：按本体关键词归类，按时效半衰期与新范式状态加权；仅经验观测，不替代 gate 裁决。

## 趋势排行

| # | 趋势 | 状态 | 当前/上期 | 加权经验 | 新范式 | 代表报告 |
|---|---|---|---|---|---|---|
| 1 | 评测、验证与证据 | 升温 | 85 / 120 (+0.07) | 56.8809 | 70 | 2026-12-30 gpucc — GPU-as-Compiler-Host |
| 2 | 编程、浏览器与工具使用 | 平稳 | 83 / 130 (-0.03) | 54.1095 | 63 | 2026-12-30 gpucc — GPU-as-Compiler-Host |
| 3 | 协议、技能与能力生态 | 降温 | 68 / 110 (-0.05) | 44.4944 | 54 | 2026-12-30 gpucc — GPU-as-Compiler-Host |
| 4 | 科研自动化与发现 | 升温 | 64 / 89 (+0.06) | 42.5764 | 52 | 2026-12-30 gpucc — GPU-as-Compiler-Host |
| 5 | 推理效率与硬件 | 降温 | 57 / 93 (-0.05) | 38.6046 | 44 | 2026-12-30 gpucc — GPU-as-Compiler-Host |
| 6 | 安全、治理与问责 | 降温 | 56 / 102 (-0.12) | 37.1870 | 45 | 2026-12-30 Kanti Tiny — Firmware-Resident Neural TTS |
| 7 | 多智能体与协作 | 降温 | 40 / 78 (-0.12) | 25.5237 | 28 | 2026-12-30 Kanti Tiny — Firmware-Resident Neural TTS |
| 8 | 模型架构与训练方法 | 平稳 | 36 / 54 (+0.01) | 23.7745 | 29 | 2026-12-30 Marlin — Recurrent KV Memory for Looped Language Models |
| 9 | 智能体运行时、沙箱与 Harness | 降温 | 35 / 59 (-0.04) | 22.8698 | 28 | 2026-12-29 AutoRAG — 把「过拟合」从缺陷改写成特性（Corpus-Overfitting RAG） |
| 10 | 记忆、上下文与状态 | 降温 | 26 / 70 (-0.22) | 17.4318 | 21 | 2026-12-30 Marlin — Recurrent KV Memory for Looped Language Models |
| 11 | 数据、合成数据与学习循环 | 平稳 | 19 / 29 (-0.00) | 12.3724 | 14 | 2026-12-30 Marlin — Recurrent KV Memory for Looped Language Models |

## 当前趋势结论

- 升温/新兴：
  - 评测、验证与证据：85 篇，较上期 -35，占比变化 +0.07，加权 56.88
  - 科研自动化与发现：64 篇，较上期 -25，占比变化 +0.06，加权 42.58
- 降温：
  - 协议、技能与能力生态：68 篇，较上期 -42，占比变化 -0.05
  - 推理效率与硬件：57 篇，较上期 -36，占比变化 -0.05
  - 安全、治理与问责：56 篇，较上期 -46，占比变化 -0.12
  - 多智能体与协作：40 篇，较上期 -38，占比变化 -0.12
  - 智能体运行时、沙箱与 Harness：35 篇，较上期 -24，占比变化 -0.04

## 趋势明细

### 评测、验证与证据
- 描述：关注可复算评测、验证闭环、证据链与正确性证明。
- 状态：升温；当前 85 / 上期 120；新范式 70；加权经验 56.88
- 证据：2026-12-30 [gpucc — GPU-as-Compiler-Host](2026-12-30/ai/gpucc-gpu-as-compiler-host编译全流水线下沉到-gpu-着色器式执行.md)
- 证据：2026-12-30 [Kanti Tiny — Firmware-Resident Neural TTS](2026-12-30/ai/kanti-tiny-firmware-resident-neural-tts254kb-语音即固件.md)
- 证据：2026-12-30 [Marlin — Recurrent KV Memory for Looped Language Models](2026-12-30/ai/marlin-recurrent-kv-memory-for-looped-language-mod.md)

### 编程、浏览器与工具使用
- 描述：关注 coding agent、浏览器/computer-use、工具调用与软件工程自动化。
- 状态：平稳；当前 83 / 上期 130；新范式 63；加权经验 54.11
- 证据：2026-12-30 [gpucc — GPU-as-Compiler-Host](2026-12-30/ai/gpucc-gpu-as-compiler-host编译全流水线下沉到-gpu-着色器式执行.md)
- 证据：2026-12-30 [Kanti Tiny — Firmware-Resident Neural TTS](2026-12-30/ai/kanti-tiny-firmware-resident-neural-tts254kb-语音即固件.md)
- 证据：2026-12-30 [Marlin — Recurrent KV Memory for Looped Language Models](2026-12-30/ai/marlin-recurrent-kv-memory-for-looped-language-mod.md)

### 协议、技能与能力生态
- 描述：关注 MCP/协议、技能、插件、能力声明、适配器与标准生态。
- 状态：降温；当前 68 / 上期 110；新范式 54；加权经验 44.49
- 证据：2026-12-30 [gpucc — GPU-as-Compiler-Host](2026-12-30/ai/gpucc-gpu-as-compiler-host编译全流水线下沉到-gpu-着色器式执行.md)
- 证据：2026-12-30 [raea — Render Anything Engine（React/TS 作为渲染目标）](2026-12-30/ai/raea-reacttypescript-as-the-render-target模型的输出直接是可.md)
- 证据：2026-12-29 [Lusor — Cloud Real-Device Farm as Agent Endpoint（云端真机群即 Agent 端点）](2026-12-29/ai/2026-12-29-lusor-cloud-real-device-agent-endpoint.md)

### 科研自动化与发现
- 描述：关注 AI 驱动科研、数学/科学发现、自动实验与论文探索。
- 状态：升温；当前 64 / 上期 89；新范式 52；加权经验 42.58
- 证据：2026-12-30 [gpucc — GPU-as-Compiler-Host](2026-12-30/ai/gpucc-gpu-as-compiler-host编译全流水线下沉到-gpu-着色器式执行.md)
- 证据：2026-12-30 [Marlin — Recurrent KV Memory for Looped Language Models](2026-12-30/ai/marlin-recurrent-kv-memory-for-looped-language-mod.md)
- 证据：2026-12-30 [raea — Render Anything Engine（React/TS 作为渲染目标）](2026-12-30/ai/raea-reacttypescript-as-the-render-target模型的输出直接是可.md)

### 推理效率与硬件
- 描述：关注推理服务、GPU/CPU、prefill/decode、吞吐延迟与专家驻留。
- 状态：降温；当前 57 / 上期 93；新范式 44；加权经验 38.60
- 证据：2026-12-30 [gpucc — GPU-as-Compiler-Host](2026-12-30/ai/gpucc-gpu-as-compiler-host编译全流水线下沉到-gpu-着色器式执行.md)
- 证据：2026-12-30 [Kanti Tiny — Firmware-Resident Neural TTS](2026-12-30/ai/kanti-tiny-firmware-resident-neural-tts254kb-语音即固件.md)
- 证据：2026-12-30 [Marlin — Recurrent KV Memory for Looped Language Models](2026-12-30/ai/marlin-recurrent-kv-memory-for-looped-language-mod.md)

### 安全、治理与问责
- 描述：关注 AI 系统的安全边界、权限、审计、问责与治理机制。
- 状态：降温；当前 56 / 上期 102；新范式 45；加权经验 37.19
- 证据：2026-12-30 [Kanti Tiny — Firmware-Resident Neural TTS](2026-12-30/ai/kanti-tiny-firmware-resident-neural-tts254kb-语音即固件.md)
- 证据：2026-12-30 [Marlin — Recurrent KV Memory for Looped Language Models](2026-12-30/ai/marlin-recurrent-kv-memory-for-looped-language-mod.md)
- 证据：2026-12-29 [DeClaude — Accountability Ledger as Community Infrastructure](2026-12-29/ai/2026-12-29-declaude-accountability-ledger.md)

### 多智能体与协作
- 描述：关注多智能体协作、群体行为、分工与涌现文化。
- 状态：降温；当前 40 / 上期 78；新范式 28；加权经验 25.52
- 证据：2026-12-30 [Kanti Tiny — Firmware-Resident Neural TTS](2026-12-30/ai/kanti-tiny-firmware-resident-neural-tts254kb-语音即固件.md)
- 证据：2026-12-30 [raea — Render Anything Engine（React/TS 作为渲染目标）](2026-12-30/ai/raea-reacttypescript-as-the-render-target模型的输出直接是可.md)
- 证据：2026-12-29 [DeClaude — Accountability Ledger as Community Infrastructure](2026-12-29/ai/2026-12-29-declaude-accountability-ledger.md)

### 模型架构与训练方法
- 描述：关注模型结构、注意力、训练方法、蒸馏与推理模型能力演进。
- 状态：平稳；当前 36 / 上期 54；新范式 29；加权经验 23.77
- 证据：2026-12-30 [Marlin — Recurrent KV Memory for Looped Language Models](2026-12-30/ai/marlin-recurrent-kv-memory-for-looped-language-mod.md)
- 证据：2026-12-29 [AutoRAG — 把「过拟合」从缺陷改写成特性（Corpus-Overfitting RAG）](2026-12-29/ai/autorag-corpus-overfitting-自演化RAG.md)
- 证据：2026-12-29 [LFM3-DFlash2 Drafters — Acceptance-Rate-Selection + Adaptive Draft Trees](2026-12-29/ai/lfm3-dflash2-acceptance-rate-selected-drafter.md)

### 智能体运行时、沙箱与 Harness
- 描述：关注 agent 运行时、沙箱隔离、会话循环与编排基础设施的演进。
- 状态：降温；当前 35 / 上期 59；新范式 28；加权经验 22.87
- 证据：2026-12-29 [AutoRAG — 把「过拟合」从缺陷改写成特性（Corpus-Overfitting RAG）](2026-12-29/ai/autorag-corpus-overfitting-自演化RAG.md)
- 证据：2026-12-29 [Mesmer Heart v4 — Co-Shrunk Model-Engine-Phonemizer](2026-12-29/ai/mesmer-heart-v4-co-shrunk-model-engine-phonemizer模.md)
- 证据：2026-12-25 [ARIS ⚔️🌙 (Auto-Research-In-Sleep)](2026-12-25/ai/2026-12-25-aris-auto-research-in-sleep.md)

### 记忆、上下文与状态
- 描述：关注长期记忆、上下文压缩、检索、状态管理与会话延续。
- 状态：降温；当前 26 / 上期 70；新范式 21；加权经验 17.43
- 证据：2026-12-30 [Marlin — Recurrent KV Memory for Looped Language Models](2026-12-30/ai/marlin-recurrent-kv-memory-for-looped-language-mod.md)
- 证据：2026-12-30 [raea — Render Anything Engine（React/TS 作为渲染目标）](2026-12-30/ai/raea-reacttypescript-as-the-render-target模型的输出直接是可.md)
- 证据：2026-12-29 [Lusor — Cloud Real-Device Farm as Agent Endpoint（云端真机群即 Agent 端点）](2026-12-29/ai/2026-12-29-lusor-cloud-real-device-agent-endpoint.md)

### 数据、合成数据与学习循环
- 描述：关注数据集、合成数据、蒸馏、数据飞轮与持续学习闭环。
- 状态：平稳；当前 19 / 上期 29；新范式 14；加权经验 12.37
- 证据：2026-12-30 [Marlin — Recurrent KV Memory for Looped Language Models](2026-12-30/ai/marlin-recurrent-kv-memory-for-looped-language-mod.md)
- 证据：2026-12-29 [Mesmer Heart v4 — Co-Shrunk Model-Engine-Phonemizer](2026-12-29/ai/mesmer-heart-v4-co-shrunk-model-engine-phonemizer模.md)
- 证据：2026-12-26 [Third-Party AI Evaluator Rolodex — Evaluator Access Mapping（评估者准入测绘）](2026-12-26/ai/2026-12-25-evaluator-rolodex-access-mapping.md)

## 本期高权重报告

- 2026-12-30 [Kanti Tiny — Firmware-Resident Neural TTS](2026-12-30/ai/kanti-tiny-firmware-resident-neural-tts254kb-语音即固件.md)（新范式）
- 2026-12-30 [Marlin — Recurrent KV Memory for Looped Language Models](2026-12-30/ai/marlin-recurrent-kv-memory-for-looped-language-mod.md)（新范式）
- 2026-12-30 [gpucc — GPU-as-Compiler-Host](2026-12-30/ai/gpucc-gpu-as-compiler-host编译全流水线下沉到-gpu-着色器式执行.md)（新范式）
- 2026-12-30 [raea — Render Anything Engine（React/TS 作为渲染目标）](2026-12-30/ai/raea-reacttypescript-as-the-render-target模型的输出直接是可.md)（新范式）
- 2026-12-29 [AutoRAG — 把「过拟合」从缺陷改写成特性（Corpus-Overfitting RAG）](2026-12-29/ai/autorag-corpus-overfitting-自演化RAG.md)（新范式）
