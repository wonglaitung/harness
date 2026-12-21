# claude-mem — Sidecar Observer Agent + Progressive-Disclosure Memory Index

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | 记忆不是「主 Agent 主动写」的，而是**旁边再跑一个 agent 边看边记**（"runs a second agent beside it that takes notes while it works"）。下一会话拿到的是一份**短索引**，细节按需再拉（progressive disclosure），而不是整段注入。另带一条明确的能力分层：13 种 agent 中，Copilot CLI / Goose / Roo Code / Warp / Zed / Amp「**能搜记忆但会话不被记录**」——读端与写端可分离 |
| 采用广度 | ☆☆☆/5 | v17.17.0，Apache-2.0，Vercel OSS Program + Greptile + SerpApi 背书；GitHub TypeScript trending **144 stars today**；适配 Claude Code / Codex / Cursor / OpenCode 等 14 个 agent |
| 时间新鲜 | ☆☆☆/5 | 已迭代至 v17.x（非首发），但「sidecar observer + 索引式披露」形态仍处扩散早期 |
| 社区热度 | ☆☆☆/5 | GitHub Trending of the Day 徽章；Awesome Claude Code 收录；无 HN 高分帖 |
| **总体判断** | ⚠️→✅ | **新范式（观察者式记忆）** — 概念创新 + 采用广度达标 |

## 技术定义 (What)

Claude-Mem 在主编码 Agent 旁边运行**第二个 Agent**，持续把主 Agent 的工作过程压缩成 observation 并落盘到 `~/.claude-mem`。下一次会话启动时不灌全量历史，而是先给一份**短索引**（what matters），只有当主 Agent 需要细节时才通过 MCP search 工具按需取回。安装即 `npx claude-mem install`，自动发现本机 agent 并接入。记忆默认留在本地，Cloud Sync 为可选付费层（$12/月，30 天试用免卡）。

## 行业痛点 (Why)

编码 Agent 的会话是无状态的：每次新会话从零开始，重读同样的文件、重问同样的问题、重踩已经修过的坑。现有解法要么靠人工写 CLAUDE.md（要人维护），要么把整段历史塞进上下文（贵且噪声大）。

## 旧范式 vs 新范式

- **旧做法**：手动维护记忆文件 / 全量历史注入 / 主 Agent 自己决定要不要记（于是它经常不记）
- **新做法**：**旁路观察者**独立记录（记录者与被记录者分离）+ **索引优先、细节按需**的渐进披露

## 生产力影响 (How)

跨会话不再重复劳动；上下文预算从「整段历史」降到「一份索引」；写端与读端解耦后，即便某个 agent 不支持写（只支持搜）仍可受益。

## 采用成本

5 分钟（一次 `npx claude-mem install`，交互式选择要接入的 agent）。学习曲线低。云同步为可见成本项。

## 采用案例

- Claude Code / Codex / Cursor / OpenCode 等被 installer 自动发现并写入 observations
- Copilot CLI、Goose、Roo Code、Warp、Zed、Amp：仅搜索，不记录（能力降级用例）

## 风险/局限

- 使用分析**默认开启**，需 `npx claude-mem telemetry disable` 关闭
- 「第二个 agent 也在跑」意味着额外推理成本与权限面扩大
- 「只搜不记」的 agent 会形成单向记忆，容易造成覆盖缺口的错觉

## 核心线索

- GitHub：https://github.com/thedotmack/claude-mem
- 首发来源：GitHub Trending TypeScript（daily）
- 当前状态：活跃（v17.17.0）
