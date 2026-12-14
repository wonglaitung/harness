# CodexHost — Cross-Machine Harness Mesh（跨机器 Harness 网格：把「Agent 跑在哪台机器」变成可寻址的路由维度）

## 技术定义 (What)
CodexHost 是一个多 Agent 桌面工作台（BytePioneer-AI），把 Codex、Claude Code、Antigravity、Grok、Pi 等 20+ 编码 Agent 收进同一界面，并提供四项原语：(1) `#` 并行跨 Agent 委派——在输入框打 `#` 唤起本地检测到的任意 Agent，为每个子任务开一个原生子会话并自动回报摘要；(2) 多 Agent 群聊——多个 Agent 与自定义角色进入同一房间，共享记忆、`@mention` 交接；(3) Cross-Harness Handoff——任务中途把完整会话上下文无损移交给另一个 Agent；(4) Multi-Machine Mesh——一键把 Mac/Linux/Windows 机器连成网格，不同机器上的 Agent 直接互相委派并流式回传结果，手机上审批与操控。

## 行业痛点 (Why)
编码 Agent 已被拆分到不同厂商的 harness 里，各自有自己的会话、记忆和权限，彼此不知道对方存在。开发者选型时被迫二选一：要么接受单一厂商的能力上限，要么在多个 CLI 之间手工复制粘贴上下文。而当工作要分布到多台机器（一台跑 GPU、一台跑 CI、一台是笔记本），「哪台机器上有哪个 Agent」又变成纯手工运维问题。

## 旧范式 vs 新范式
- **旧做法**：一个会话 = 一个 harness = 一台机器。跨 Agent 协作靠人搬运上下文；跨机器协作靠 SSH 与人工调度。「Agent 身份」与「硬件位置」被绑死。
- **新做法**：会话是可路由对象：Agent 与机器被解耦成两个正交维度，编排层按「能力」派任务而非按「进程在哪」派任务。跨 harness 交接时不丢上下文，跨机器委派时不改 Agent 代码——Harness 从「应用」降级为「网格里的一个节点」。

## 生产力影响 (How)
任务可按最擅长的 Agent 分配：让 Claude Code 写登录逻辑、Antigravity 做 UI、Grok 查最新 OAuth 规范、Codex 审 diff 跑单测，全部在一个房间里完成并各自回报。多机器 mesh 让「重型任务扔给 GPU 机器、轻任务留在笔记本」不需要运维脚本。

## 采用成本
桌面 App 开箱即用（含独立版与增强官方 Codex Desktop 两种模式，桌面/Web/移动实时同步）。主要成本不是安装，而是组织纪律：需要定义群聊里的角色所有权与 `@mention` 交接规则，否则多 Agent 同室会放大互相推翻。

## 核心线索
- GitHub：https://github.com/BytePioneer-AI/codex-host
- 来源：https://github.com/trending/typescript?since=weekly
- 发布时间：2026-12-14
