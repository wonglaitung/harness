# Orca — Surface-Portable Session（会话跨面可携 + 订阅席位 Bot 编队）

## 技术定义 (What)
Orca 是一个开源的「Agent IDE」：它本身不是模型，而是把用户已经订阅的 Claude Code / Codex 包成可寻址的 Bot——你在 Slack、Linear 或 GitHub 上 @ 它，它跑完给你一个带测试的 PR。核心结构创新是「同一个会话可以在 Chat UI、原生 CLI、手机 App、Slack 线程之间迁移而不丢上下文」，并让一个协调者 Agent 把任务拆给多个在独立 git worktree 里运行的 worker Agent。

## 行业痛点 (Why)
编码 Agent 目前是「一次性终端会话」：关掉终端就丢失上下文；在 IDE 里跑的东西同事无法寻址；手机/Slack 上无法接续；想并行跑多个任务就得手工开多个 worktree、自己管理隔离与回收。同时用户已经付了 Claude/ChatGPT 订阅费，却要为了协作能力再买一套 SaaS。

## 旧范式 vs 新范式
- **旧做法**：Agent 会话 = 绑在单一界面上的进程。IDE 插件只能在本机 GUI 里用，CLI 只能本人坐在终端前用，要多人协作就得把代码/上下文搬到云端 SaaS，再用厂商自己的 API key 重新计费。
- **新做法**：会话 = 可跨面迁移的一等对象；Bot = 组织可寻址成员，但算力账单仍然挂在用户自己的订阅席位上。异步入口（Slack/Linear/GitHub issue）+ 同步入口（IDE/Chat/CLI）+ 移动端（审批与追问）= 同一会话的四个面；worktree 成为并行隔离的默认单位，而「Needs you」把需要人类决策的点收敛成单一收件箱。

## 生产力影响 (How)
把「Agent 干活」从坐席式劳动变成发包式劳动：任务可以从 issue tracker 直接进来，人只在审批点和 diff 评审点出现。协调者+worker 的 worktree 并行让单人可以同时推进多条互不干扰的分支，而不必手工 git stash / 换目录。

## 采用成本
低-中。安装即用，自带运行环境（不需要 Node），沿用已有 Claude Code/Codex 登录；成本是团队需要接受「Bot 是成员」的协作习惯，以及每台执行机需要配置 SSH/远程 server 才能让会话在笔记本休眠后继续跑。

## 核心线索
- GitHub：https://github.com/stablyai/orca
- 来源：https://github.com/stablyai/orca
- 发布时间：2026-12-05
