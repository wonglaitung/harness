# botmux — Adopt-not-Takeover Session Bridge

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ★★★★/5 | 文档明确把「桥接一个正在运行的会话」与「重启并接管」拆成两种语义（Running / History），并立下"绝不改变原终端焦点/布局/尺寸、detach 不杀进程"的硬约束；"只列出机器人自己那个 CLI"是对"CLI 静默替换"的防御性设计 |
| 采用广度 | ★★/5 | 30+ CLI 适配器（Claude Code / Codex / Grok / OpenCode / Antigravity 等）、飞书 + 企业微信双网关、macOS 原生签名 App 已发布；但生态尚在早期 |
| 时间新鲜 | ★★★★/5 | 2026-12 仍在日更，GitHub Trending TypeScript 当日入榜 |
| 社区热度 | ★★/5 | 当日 +20 stars，HN 未见讨论；热度主要在中文开发者圈 |
| **总体判断** | ⚠️ | **观察中的新范式**（概念分层清晰、约束明确，但社区验证尚不足） |

## 技术定义 (What)

botmux 是一个 IM ↔ AI 编程 CLI 的双向桥。架构是 supervisor → per-bot daemon → per-topic worker → CLI process，中间夹一个 session backend（默认 tmux）。

`/adopt` 是这个架构下最重要的原语：把**已经在本地跑着的** CLI 进程拉进一个聊天话题。之后你在飞书里发的每条消息被"打"进那个终端，终端的输出被转成流式卡片同步回来（标为 "🖥️ Local terminal turn"）。`/adopt <session ID>` 则走另一条路径——用 `--resume` 重新拉起进程，此时 botmux 才是进程的所有者。

## 行业痛点 (Why)

Agent-SDK 路线的天花板：你只能拥有 SDK 暴露出来的东西，memory、plan mode、hooks、MCP、`/` 命令、续接语义都得靠 SDK 版本追赶。而远程接管路线的代价：把终端所有权交出去，人和人、人和 Agent 会互相抢焦点。

## 旧范式 vs 新范式

- **旧做法**：IM 里的 AI 编程机器人 = 一个降级重写的 Agent；或者 = 一个远控终端（原终端被占用）。
- **新做法**：IM 话题 = 一个正在运行的终端进程的**视图**。进程不动，视图可以有很多个；detach 只拆视图。

## 生产力影响 (How)

1. **任务不再绑在工位上**：写代码/查故障/评审都可以"发起在桌面、追在手机上、收尾回桌面"。
2. **多机器人并行评审**：同一个 diff 拉不同 CLI 进群互相补位，而不是排队等一个人。
3. **升级红利继承**：CLI 自己的能力迭代不用等桥重新实现。
4. **On-call 场景**：把机器人拉进值班群 @ 它查日志。

## 采用成本

- 安装：`curl -fsSL ... | sh` 或 `npm i -g botmux`；Windows 需 WSL2。
- 配置：`botmux setup` 扫码，自动创建飞书应用/权限/发布，扫码人成为管理员。
- 运维：进程数 = 1 supervisor + N bot daemon + M active topic worker；dashboard 默认 7891。
- 隐性成本：会话桥接依赖 tmux 等后端存活；适配器在 CLI 接口/续接语义变更时仍需跟进。

## 采用案例

- 团队内部（作者所在公司）：多话题并行、角色与团队配置、语音总结均为官方文档中的既有场景。
- 值班答疑（Oncall 模式）：@ 机器人分析日志、定位问题。
- 代码评审：多 bot 对同一改动交叉检查。

## 风险/局限

- 桥接到"活会话"意味着**写入的是真实终端**：权限模型和 who-can-adopt（仅召唤卡片的人可用）是必要但不充分的安全边界。
- 一个话题只允许一个 adopted 会话；会话搬到别的群需重新操作。
- 依赖 IM 平台（飞书/企微）的连接与权限，平台侧变更会直接打穿。
- 社区验证薄弱：目前只有 Trending 级别热度，无独立第三方深度评估。

## 核心线索

- GitHub：https://github.com/deepcoldy/botmux
- 文档（架构）：https://deepcoldy.github.io/botmux/en/architecture
- 文档（会话接入）：https://deepcoldy.github.io/botmux/en/adopt
- 发现来源：GitHub Trending TypeScript 2026-12-05（+20 stars/day）
- 当前状态：活跃开发中（beta 期，macOS 原生 App 已签名公证）
