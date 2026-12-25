# Qwen4-35B-A3B Harness Adapter — 一个 LoRA 适配器通吃所有推理档位

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | **Harness Adapter**：权重在 agent harness（给模型提示词与工具的那层软件）里用 RL 训练；本次新增 **multi-reasoning-level 单一适配器**——一个 LoRA 同时覆盖 `low`/`high`/`xhigh` 三档 |
| 采用广度 | ☆☆☆/5 | Hugging Face 官方 `harness-hub` 组织；社区已有 `harness-adapter` tag 下的多个 harness/模型组合（Pi、其他编码 agent） |
| 时间新鲜 | ☆☆☆☆☆/5 | 发布 2026-12-18（<6 个月）；前作 harness-adapters-at-scale 亦为近期 |
| 社区热度 | ☆☆☆/5 | HF 官方博客 + Hub 分发 + 开源训练配方（TRL AsyncGRPOTrainer + UltraTerminal 数据集） |
| **总体判断** | ✅ | **新范式** |

## 技术定义 (What)

Harness Adapter = 一小撮用 RL 在"agent harness 内部"训练出来的低秩权重（base model 冻结）。
- 目标函数不是"答对更多题"，而是**每个解出任务的输出 token 数与工具调用数更少**
- 本次突破：以往一个适配器只在单一推理档位训练（chat template 会改一句 system prompt 来声明 effort，适配器只见其中一版），因此档位之间不迁移。本次用 `AsyncGRPOTrainer` + `UltraTerminal` 数据集，训出覆盖三档的单一适配器

## 行业痛点 (Why)

模型能力上去了，但"在 agent 里跑得贵"是独立问题。同一 solve rate 下，token 用量可以差 20%+。而适配器训练往往与单一 harness、单一 reasoning level 硬绑定，导致每换一个 harness 就得重训。

## 旧范式 vs 新范式
- **旧做法**：换 harness / 换 effort / 换模型 → 重训适配器；靠"模型自己省着用"或人工调 max_tokens
- **新做法**：把适配器当作**可分发工件**（Hub 上带 tag 可浏览），一个适配器对齐 harness × effort 维度；训练配方与数据集一并开源

## 生产力影响 (How)

- SWE-bench Pro Hard：适配器在 `high` 下每个解出尝试比 base 在 `low` 下**少 21% 输出 token**，且 solve rate 同为 **69.3%**（avg@3）
- 口号化表达：**"Think like high, spend like low"**
- 同时提供 merged GGUF，可在本地 llama.cpp 跑

## 采用成本

低（消费端）：Hub 上直接取适配器或 GGUF。
中（生产端）：需要 harness 可插 LoRA，且需自备任务轨迹数据做 RL。

## 采用案例
- Qwen3.8-27B 的首个 Pi 适配器（thinking disabled 训练）
- Qwen4 预览版适配器（`xhigh` 训练）
- 社区自建的多个 harness-adapter

## 风险/局限
- 适配器与 harness 强绑定（Pi），换 harness 未必迁移
- 早期实验显示同 reasoning level 跨 harness 迁移更好，跨 effort 迁移不佳 → 本次结论需复现
- 收益以 token 计量，未计入训练成本

## 核心线索
- 博客：https://huggingface.co/blog/qwen4-harness-adapters
- 模型卡：https://huggingface.co/harness-hub/Qwen4-35B-A3B-pi-adapted
- 前作：https://huggingface.co/blog/harness-adapters-at-scale
- 发布时间：2026-12-18
- 当前状态：活跃（Hub 分发 + 社区扩展）
