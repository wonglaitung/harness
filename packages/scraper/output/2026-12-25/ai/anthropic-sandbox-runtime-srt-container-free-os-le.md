# Anthropic Sandbox Runtime (srt) — 无容器的 OS 级 Agent 沙箱

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | 提出 **Dual Isolation Model**（文件隔离与网络隔离必须同时存在，缺一即失效）；把沙箱从「容器编排」下沉为「任意进程树的 OS 原语包装」 |
| 采用广度 | ☆☆☆/5 | Anthropic 官方研究预览，为 Claude Code 而生；设计上直接以「在 MCP server 启动命令前加一个 `srt`」为接入方式，覆盖整个 MCP 生态 |
| 时间新鲜 | ☆☆☆☆☆/5 | 2026-12 首发（Beta Research Preview），GitHub trending 当日在榜 |
| 社区热度 | ☆☆☆/5 | GitHub trending 当日 +435 stars；官方仓库 anthropics/sandbox-runtime |
| **总体判断** | ✅ | **新范式（观察中）** |

## 技术定义 (What)

一个 CLI + 库，**不用容器**就能对任意进程（Agent、本地 MCP server、bash 命令）施加文件系统 + 网络 + Unix socket 限制：
- macOS：动态生成的 Seatbelt profile（`sandbox-exec`）
- Linux：`bubblewrap` + 网络命名空间移除，流量强制走宿主 Unix socket 代理
- Windows：专用 `srt-sandbox` 本地账户 + WFP 出网围栏 + 写受限令牌
- macOS 上还能读系统 sandbox violation 日志做**实时告警**

## 行业痛点 (Why)

给 Agent 做隔离，过去必须上 Docker / Firecracker / gVisor —— 要编排器、要 KVM、要改工具链。而绝大多数 Agent 的真实威胁面是「一个本地 MCP server 能读 `~/.ssh/id_rsa`」这种小问题，用不上整套虚拟化。

## 旧范式 vs 新范式

- **旧做法**：Docker / microVM / 用户态内核（gVisor）；沙箱是平台能力，需要编排器与 RuntimeClass；MCP server 默认全权运行
- **新做法**：沙箱是**一行命令前缀**。`"command": "srt"` 套在任意 MCP server 外面即生效；默认拒绝一切写与出网，只手动开洞（write 是 allow-only，network 是 allow-only，read 是 deny-then-allow）

## 生产力影响 (How)

- Agent 安全从架构决策降级为**配置项**（一个 `~/.srt-settings.json`）
- 无需容器运行时即可在笔记本本机开发时保持同等隔离
- 反过来说：MCP 生态里「未经沙箱的服务器」从此变成显式的不作为

## 采用成本

极低。`npm i -g @anthropic-ai/sandbox-runtime`，改一个 JSON 字段即可接入。API 与配置格式明确标注可能变动（Beta）。

## 采用案例

- Claude Code 内部用于更安全地运行 Agent
- 文件系统 MCP server：套上 `srt` 后写入 `~/sensitive-folder` 直接 EPERM

## 风险/局限

- Beta Research Preview，配置格式会变
- Firecracker vs gVisor 对比文（E2B）指出：若 Agent 需要在沙箱内跑 Docker / 需要内核块设备 / 需要 GPU，这套 OS 原语方案不够，仍需 microVM
- Windows 路径依赖机器级 WFP 过滤器，企业环境兼容性待验证

## ⚠️ 关联观察

同日 HN 有 E2B 的《Firecracker vs gVisor for AI Agent Sandboxes》（212 pts），说明「Agent 沙箱选型」正在成为一个独立的架构决策类别 —— srt 把这条决策的下半段（足够轻的场景）标准化了。

## 核心线索

- GitHub：https://github.com/anthropics/sandbox-runtime
- 安装：`npm install -g @anthropic-ai/sandbox-runtime`
- 发现来源：GitHub Trending TypeScript（2026-12-24，+435 stars today）
- 当前状态：活跃（Beta Research Preview）
