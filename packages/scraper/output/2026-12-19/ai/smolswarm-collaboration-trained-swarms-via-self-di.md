# SmolSwarm — Collaboration-Trained Swarms via Self-Distillation

## 技术定义 (What)
把 Qwen3.5-9B 在自身成功的多智能体协作轨迹上做自蒸馏，使小规模 swarm（4 Agent）在无层级、无预设分工的消息板协作中达到 16 Agent 基座队的准确率，且 token 消耗大幅更低。

## 行业痛点 (Why)
Swarm 的 token 成本失控（PyBot 消耗 1,000 Agent / 近半万亿 token）；以及评测上无法把"协作收益"从"单纯多花推理算力"里解耦。

## 旧范式 vs 新范式
- **旧做法**：靠扩 Agent 数量换准确率；或用 RL + 集体奖励训练协调；训练数据取单题正确解。认为"更好的解题者"就是"更好的队友"。
- **新做法**：只用自己成功的协作轨迹做自蒸馏（极简配方，非 RL）。训练规模小（4 人队）可外推到 16 人队；发现单解微调提升 solo 但降低团队表现。

## 生产力影响 (How)
4 个后训练 Agent ≈ 16 个基座 Agent 的准确率；等 token 预算下 4 协作 Agent 优于 1 Agent 且有 >2.4× 延迟加速；最难 AoPS 题上训练与基座差距达 11.2 个百分点。全栈开源（模型+数据集+训练评测代码+Pi Swarm）。

## 采用成本
低：权重/数据集/代码/终端扩展全部开源。需 Qwen3.5-9B 级自蒸馏算力 + Legion 框架。前提是任务存在可验证解。

## 核心线索
- GitHub：https://github.com/huggingface/smol-swarm
- 来源：https://huggingface.co/blog/smolswarm
- 发布时间：2026-12-19
