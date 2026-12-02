# MolmoWeb 2 — Open RL Recipe for Visual Web Agents（开放式 RL 配方：web agent 从自身经验继续变强）

## 技术定义 (What)
Ai2 发布的开放视觉 web agent 家族（4B/9B/27B），基于 Qwen3.5/Qwen3.6，两阶段 SFT 后在真实网站上做异步强化学习。与以往只开放「模仿学习」不同，它同时开放了 RL 训练代码、数据生成流水线、评测 harness 和 62K 条浏览器轨迹数据，让社区能复现「agent 靠自身经验变强」的完整配方。

## 行业痛点 (Why)
最强的 web agent 几乎全是闭源，研究者和开发者既看不到它们如何学习，也无法把它们适配到自己的网站与工作流。而开源 agent 大多停在「模仿演示」阶段，长时序任务（几十步、跨网站）一错就崩。

## 旧范式 vs 新范式
- **旧做法**：web agent = 闭源黑盒 + 只能 SFT 模仿人类演示轨迹；训练好的模型即终点，无法用自身经验继续提升；安全对齐是独立的后处理层。
- **新做法**：web agent = 开放配方：SFT 打底 → 在真实网站上异步 RL（judge 对整个浏览过程做单次评分，而非逐截图调用）→ 模型从自己的成功/失败中学习。同时把「拒绝」当作可训练技能：仅 4K 条一步拒绝样本就让 27B 模型的 WebTailBench-Refusals 拒绝率从 61.9% 升至 95.5%，且在只奖励良性任务完成的 RL 阶段**保持不变**（95.5%）——说明少量安全训练可泛化出训练集外的拒绝能力。

## 生产力影响 (How)
对做浏览器自动化的团队：拿到一个可自托管的 4B 小模型起点（Pareto 前沿），能在自己的目标网站上继续 RL 迭代，而不必等待闭源 API。异步 RL 让训练步速约快 3 倍（≈3x）。27B 在 Odysseys 复杂任务完美完成率 46.0%（超过 Claude Opus 4.6 报告的 44.5%），Online-Mind2Web 75.3%（GPT-6 Luna judge），WebVoyager 94.2%。

## 采用成本
中等：需要浏览器执行环境 + 异步 RL 基础设施 + judge 模型；4B 可单机起步，27B 需要多卡。数据已备好（MolmoWebMix2 62K 轨迹）。

## 核心线索
- GitHub：https://github.com/allenai/molmoweb
- 来源：https://huggingface.co/blog/allenai/molmoweb2
- 发布时间：2026-12-03
