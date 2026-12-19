# Kernel Authoring for Silicon Outside the Training Distribution

## 技术定义 (What)
只给模型 Etched 硬件的编程模型与架构文档（不在训练数据中），模型即在 28 小时内产出数值正确的 Kimi-K3 Gated MLA kernel 并优化到 roofline 的 97%。

## 行业痛点 (Why)
为新硅片开发优化 kernel 需要深度硬件知识 + 漫长手工调优，是"团队周/月"级工作；每换一种硬件就重交一次学费，成为模型能力扩散到异构算力的瓶颈工序。

## 旧范式 vs 新范式
- **旧做法**：专家工程团队读硬件文档→手写 kernel→反复 profiling 调优；模型仅作写代码助手，其泛化能力从不在新硬件上被检验。
- **新做法**：把硬件文档当作 Agent 的全部先验，靠测量反馈驱动优化循环；把"训练域外"设为题设条件，把 roofline 百分比设为收敛判据。

## 生产力影响 (How)
28 小时达 97% roofline（cosine>0.999）；对已被专家+Agent 优化过的 Kimi-K3-2.8T 再榨出 prefill 吞吐 +14.2%；DeepSeek-V3.1 decode 在 C=1/16/256 分别 +27%/+49%/+116%；Kimi KDA decode @C=8 +21.25%。

## 采用成本
非公开可用（OpenAI×Etched 联合演示）。主要成本是 GPU 时间（28–30 小时量级）而非人力月；需硬件文档 + 可测量反馈回路。

## 核心线索
- GitHub：
- 来源：https://openai.com/index/faster-inference-with-etched
- 发布时间：2026-12-19
