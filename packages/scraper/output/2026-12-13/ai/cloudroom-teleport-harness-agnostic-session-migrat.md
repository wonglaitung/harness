# Cloudroom Teleport — Harness-Agnostic Session Migration（会话即可迁移对象：把"Agent 跑在哪台机器上"从身份变成位置）

## 技术定义 (What)
Cloudroom 把任意编码 Agent harness（Claude Code / Codex / Pi / OpenCode 等 7 种，跨 4 种原生协议）作为各自的 CLI 跑在独立云沙箱里，每个沙箱自带独立 Git 分支与独立 Linux 用户。Rust 写的 cloudroom core 只负责沙箱、进程、队列、历史记录与恢复，不接管 Agent 的 loop、工具与登录。关键机制是 Teleport：core 记录每个 harness 的**原生会话**，Teleport 冻结该会话 → 迁移历史 → 在另一端（Mac ↔ 云）以同一 chat、同一模型、同一 effort 恢复。也就是说"会话"第一次成为与 harness 和机器都解耦的可迁移对象。

## 行业痛点 (Why)
编码 Agent 是命令行程序，跑在一个终端、一台电脑上，机器睡眠即中断。而厂商云方案是闭环的：Claude Code on the web 只能跑 Claude Code，Codex cloud 只能跑 Codex。用户的真实约束是"我在 Mac 上开始、想在云上继续、且不想被锁进某一家 harness"，现有产品都无法满足。

## 旧范式 vs 新范式
- **旧做法**：厂商托管的单一 harness 云（Claude Code on the web / Codex cloud）：会话属于厂商，harness 不可换，机器不可迁移，历史不可携出。
- **新做法**：Harness 中立 + 会话可迁移：本地与云端是同一个会话的两个位置，而非两套系统。core 只做基础设施（沙箱/进程/队列/历史），会话保真度以"harness 原生记录"为基准，因此换 harness 不丢上下文、换机器不丢会话。

## 生产力影响 (How)
长任务（数小时的迁移/重构/审计）不再受笔记本睡眠约束；同一套自托管 core 可服务多 harness，团队可按任务选 harness 而不被历史绑定。对自托管用户，历史留在自己磁盘、Agent 以无管理员权限的独立用户运行，审计面可控。

## 采用成本
中。提供 macOS/Windows/Linux 桌面 App（自更新）或 Ubuntu 24.04 上 curl 安装 core（需 Rust 1.89+ 自行构建时）。需为每个可信用户分配一台机器（因 Agent 关闭审批提示）。Apache 2.0。

## 核心线索
- GitHub：https://github.com/davidondrej/cloudroom
- 来源：https://github.com/trending/typescript?since=daily
- 发布时间：2026-12-13
