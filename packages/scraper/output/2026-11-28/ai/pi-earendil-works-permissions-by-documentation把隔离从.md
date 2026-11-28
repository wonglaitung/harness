# Pi (earendil-works) — Permissions-by-Documentation

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | 提出一个可与「沙箱即 Harness 原语」正面对撞的立场：权限系统不是 harness 组件，而是**部署形态的四选一**；并把「隔离不覆盖什么」写成显式残余风险清单（挂载、`~/.pi/agent` 凭证、环境变量、仅工具隔离不约束宿主进程） |
| 采用广度 | ☆☆/5 | 单一 monorepo（7 个包：chord / telemetry / ai / durable / agent-core / coding-agent / tui），已有真实集成 OpenClaw、pi-chat；尚无第三方生态复用该隔离矩阵 |
| 时间新鲜 | ☆☆☆☆/5 | GitHub Trending TypeScript 2026-11-28（+235 stars today）；文档站 pi.dev / docs.pi.dev 在线，npm 包 `@earendil-works/pi-coding-agent` 已发布 |
| 社区热度 | ☆☆☆/5 | GitHub Trending TS 日榜 +235 stars；Discord 社区入口；README 注明"新贡献者的 issue/PR 默认自动关闭，维护者每日复审"——高关注、低接纳的强信号 |
| **总体判断** | ✅ | **新范式（Harness 安全边界层）**：概念创新 + 时间新鲜 + 社区共鸣 3 点成立 |

## 技术定义 (What)

Pi 是一个**刻意减特性**的编码 Agent harness。它显式不做三件事：
1. **不内置权限系统**——不限制文件系统、进程、网络、凭证访问，默认以启动者身份运行；
2. **不打包 sub-agents 和 plan mode**——需要就装一个包；
3. **不内置隔离**——而是把隔离写成**文档里的四条可替换路径**。

四条路径的差异正是这套范式的实质内容：

| 方法 | Pi 在哪跑 | 隔离什么 | 凭证处理 | 适用 |
|---|---|---|---|---|
| Plain Docker | 容器 | Pi + 内置工具 + `!` 命令 + 扩展 | 凭证传入容器 | 最简单的本地边界 |
| Docker Sandboxes | 托管沙箱 | 同上 | **真 key 留在宿主，由代理替换** | 不暴露真实 provider key |
| OpenShell | 本地/远端沙箱 | 同上 | 策略化凭证 + 推理路由 | 文件/进程/网络/凭证全策略 |
| Gondolin 扩展 | **宿主** | 仅内置工具与 `!` 命令 | Pi 凭证留宿主，但命令继承宿主环境变量 | 只把工具执行下沉 micro-VM |

反向地，Pi 也把"隔离挡不住什么"逐条列出：读写挂载会改宿主文件、挂 `~/.pi/agent` 等于交出凭证与全部会话、传入的环境变量在容器内可见、网络仍可外发、仅工具隔离不约束宿主 Pi 进程与未走隔离后端的扩展工具。

## 行业痛点 (Why)

上一代编码 Agent 把沙箱做成**内置原语**（内置权限配置 + 逐命令协商）。这带来三个问题：
- **harness 变重**：策略、UI 协商、产品逻辑耦合在同一个二进制里；
- **边界不可审**：用户只知道"vendor 说安全"，不知道自己实际暴露了什么，也不知道挂了哪些东西；
- **与既有基础设施重复**：企业已经有容器、VM、策略网关，却被迫改用 vendor 自研的一套。

Pi 的赌注是：**用户真正需要的不是内置权限系统，而是一张能读懂、能替换、能对照既有基础设施的边界矩阵。**

## 旧范式 vs 新范式

- **旧做法**：沙箱是 harness 的一等原语，权限由内置系统逐命令协商；功能默认全量打包；安全边界由 vendor 定义。
- **新做法**：Harness 保持无权限系统的最小内核，边界交给 Docker / Docker Sandboxes / OpenShell / Gondolin 四选一；用对照表把"边界形状 + 残余风险"写成可审契约；缺什么功能就装什么包（extensions / skills / prompt templates / themes 打包为 Pi packages，走 npm 或 git 分发）。

## 生产力影响 (How)

- **安全评审可落地**：评审对象从"信 vendor"变成"审一张 4 行部署矩阵 + 9 条残余风险"，可直接映射到已有 Docker / OpenShell 规范。
- **凭证工程有现成模式**：`sbx secret set-custom` 让沙箱只拿到 OAuth 形状占位符，代理只在出站到 `api.anthropic.com` 时替换成真 token——Agent 凭证零落地。
- **可复现构建**：installer 钉死全部依赖；Nix 路径可离线构建（模型目录由 `nix/model-catalog.json` 钉版本），适合受限网络与审计环境。
- **嵌入而非替换**：同一内核可作为 CLI、print/JSON 模式、RPC 服务、TypeScript SDK 使用，便于接进已有平台。

## 采用成本

- **上手**：`curl -fsSL https://pi.dev/install.sh | sh` 一行；Node.js ≥ 22.19。
- **真正落地**：必须自建隔离（写 Dockerfile / 配 sbx kit / 起 OpenShell gateway），这部分工作只是从 harness 转移到了部署侧。
- **认知成本**：裸跑 Pi = 零防护。README 明确写了这一点，但"没有内置权限系统"极易被误读为"不需要权限"。

## 采用案例

- **OpenClaw**：README 直接指向的真实集成（`github.com/OpenClaw/OpenClaw`）。
- **pi-chat**：Slack/聊天自动化与工作流，证明内核可脱离终端复用。
- **`@earendil-works/chord`**：跨进程对象运行时（契约、文档、store、热重载插件、HTTP、worker、web/终端客户端）——同一套 packages 被用于非编码场景。

## 风险/局限

- **默认不安全**：无内置权限系统，误用成本高；残余风险清单虽诚实，但需要人真的读。
- **Gondolin 路径存在割裂**：宿主 Pi 凭证留宿主，但命令继承宿主环境变量；未委派到隔离后端的扩展工具仍在宿主跑。
- **远端 gateway 不绑定宿主目录**：必须显式 upload/download，工作流与本地体验不一致。
- **替代方案成本外移**：把安全责任交给部署方，小团队/个人用户实际上可能什么都不做。
- **生态早期**：仍是单仓 + 少量集成，无第三方复用隔离矩阵的证据。

## 核心线索

- GitHub：[https://github.com/earendil-works/pi](https://github.com/earendil-works/pi)
- 隔离文档：[https://pi.dev/docs/latest/containerization](https://pi.dev/docs/latest/containerization)
- 首发来源：GitHub Trending（TypeScript，2026-11-28，+235 stars today）
- 发布时间：2026-11（npm `@earendil-works/pi-coding-agent` 在线）
- 当前状态：活跃（Discord 社区 + 每日 issue 复审 + RFC 渠道）
