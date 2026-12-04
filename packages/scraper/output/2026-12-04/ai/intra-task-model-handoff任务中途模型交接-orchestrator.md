# Intra-Task Model Handoff（任务中途模型交接 / Orchestrator）

## 技术定义 (What)
把「模型选择」从会话级的静态路由，改造成任务内部逐阶段的动态交接。Google Antigravity 的 Orchestrator 在同一个任务里让 Carbon（重推理/验证）与 Hydrogen（快速执行，四级可调思考深度）来回切换：Carbon 先测绘架构、出计划，交给 Hydrogen 写代码、更新依赖、跑测试；Hydrogen 撞到意外摩擦时，Carbon 再回场接管。官方称在 Terminal-Bench 4.0 上接近 Carbon 的成功率，同时快 19%、配额省 24%。

## 行业痛点 (Why)
静态 model router 在长任务上系统性失效：它在第一轮就猜「这任务有多难」，然后把整个 session 锁死在一个模型上。但长任务的复杂度是中途变的——新依赖浮出、测试失败暴露出隐藏耦合、计划阶段和编码阶段的认知需求根本不同。用单点判断去覆盖全程，必然一头是浪费、另一头是失败。

## 旧范式 vs 新范式
- **旧做法**：会话级模型锁定：prompt 进来 → router 估难度 → 全场用同一模型。要么全程用最强模型（贵、慢），要么全程用便宜模型（复杂任务上崩）。
- **新做法**：任务内交接：模型选择变成任务状态机上的转移函数，而非入口处的一次性判断。重推理模型与快执行模型各自承担自己擅长的阶段，并可因「摩擦」这一信号回切。强弱模型从「竞争关系」变成「交接关系」。

## 生产力影响 (How)
在同等成功率下降低 19% 时延与 24% 配额消耗 —— 意味着「用最强模型保正确性」和「用便宜模型保预算」不再互斥。对长时程编码 Agent 的经济性影响直接，因为这类任务的成本主要由「全程最强模型」造成。

## 采用成本
中。需要平台层原生支持（Orchestrator 目前是 Antigravity 内置，desktop / CLI / IDE 扩展三端共享），自行实现需构建任务状态机、交接契约与摩擦检测信号。

## 核心线索
- GitHub：
- 来源：https://blog.google/innovation-and-ai/technology/developers-tools/google-antigravity-varun-mohan/
- 发布时间：2026-12-04
