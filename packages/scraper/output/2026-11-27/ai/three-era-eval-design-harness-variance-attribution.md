# Three-Era Eval Design + Harness-Variance Attribution（三代评估划分 + Harness 方差归因）

## 技术定义 (What)
Hugging Face 提出的评估设计分层：第一代「问答式」（MMLU/GPQA，答案是键值比对）；第二代「Agentic」（SWE-bench/WebArena，评的是 agent 在环境里改了什么）；第三代「团队/集群」（评的是一组 agent 共同产出了什么）。每一次世代跃迁都会引入新的可影响分数的软件层，因此必须把「harness 方差」当作一等评估误差来源来归因，而非把它当作噪声忽略。

## 行业痛点 (Why)
同一个模型换个 agent harness，准确率能差 29.9 个百分点（Terminal-Bench 审计结论）。这意味着大量「模型能力对比」其实是「harness 对比」的伪装；而评估方法、代码、数据不公开时，外部无法看出分数里有多少来自模型、多少来自脚手架。

## 旧范式 vs 新范式
- **旧做法**：单一分数排行榜：给定 benchmark → 跑模型 → 报一个数字。评估构建过程不公开，错误（题目写错、grader 写错）只能靠偶然发现；模型排名变化被默认解读为模型能力变化。
- **新做法**：分数即「claim → task → environment → grader → harness → score」六环链条的产物，每一环都要可归因、可复核。公开策略按组件分层（任务、环境、grader、harness 哪些开放、哪些留作保护），并把「评估自身的错误」也作为公开产物（"分享怎么建的，包括哪里搞错了"）。同时把 agent 工作过程本身升格为可共享对象（Traces / Benchmarks / Environments 三种 hub 原语）。

## 生产力影响 (How)
对模型厂商：发布公告里必须同时披露 harness 配置，否则分数不可比。对企业选型：采购评估应固定 harness 后横向比模型，或至少在换模型时重选 harness。对 eval 作者：HF hub 上约 3500 个排行榜、评估数据集一年增长 16 倍（约 1.7 万），复用 Traces/Environments 可省去大部分基础设施工作。

## 采用成本
低—中。复用 HF Traces/Environments/Benchmarks 原语可零成本起步；成本主要在「harness 固定 + 归因」这一步的纪律，以及把构建过程中的错误公开所带来的组织阻力。学习曲线约数天。

## 核心线索
- GitHub：https://huggingface.co/blog/agentic-evals
- 来源：https://huggingface.co/blog/agentic-evals
- 发布时间：2026-11-27
