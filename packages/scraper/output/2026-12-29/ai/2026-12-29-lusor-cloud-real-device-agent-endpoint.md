# Lusor — Cloud Real-Device Farm as Agent Endpoint（云端真机群即 Agent 端点）

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | 明确区分「模拟器」与「真机」：iOS Simulator 只能跑你自己编译的 app，**没有 App Store 安装态、没有已登录的消费者状态**；Lusor 把「用户真正在用的那些 app」变成 Agent 可操作对象，并提供 `phone.*` 确定性脚本 ↔ AI Agent 回退的双模态 |
| 采用广度 | ☆☆☆/5 | 407 forks / 2,734 stars；npm 双包（`@lusor/sdk`、`lusor-ai`）；支持 Claude / ChatGPT / Cursor / Codex / Grok / Hermes / Pi 七个 harness；云端 MCP 端点 |
| 时间新鲜 | ☆☆☆☆☆/5 | 仓库创建 2026-10-01，距今约 3 个月，仍处 early 期 |
| 社区热度 | ☆☆☆/5 | GitHub Trending TS 日榜 +920 stars today；AndroidWorld 官方自测 116/116（Mobilerun grader）、114/116（Google 原 grader），中位 48.2s/任务，总模型成本 $2.95 |
| **总体判断** | ✅ | **新范式** |

## 技术定义 (What)
把**真实 iPhone / Android 手机**（本地自己的机器，或 Lusor 云端机房里的机器）变成 Agent 的标准化端点。三种接入姿势：
1. **本地 Android CLI**：`npx lusor-ai`，走 Wi-Fi (`adb connect` / 无线调试)、USB `adb` 或 Emulator —— 不需要 Mac、不需要账号。
2. **本地 iPhone CLI**：需要 Mac + Xcode 跑 Lusor WebDriverAgent runner，走隔离隧道（`--wda-url`）、`iproxy` 或 Simulator；iOS 27 起可用 TestFlight beta 走 Wi-Fi 免电脑配对。
3. **云真机**：Cloud Android 手机 $40/月/台，无本地硬件需求。
另有远程 MCP 端点 `https://mcp.lusor.ai/mcp`，以及经由 CDP 把 Playwright 接到 Android Chrome。

## 行业痛点 (Why)
所有 Agent 的「手机能力」都存在同一个谎：**你能碰的 app 和你不敢装的 app 不是同一个 app**。
- 模拟器能装的只有「自己编译的包」，缺少真实登录态、真实支付态、真实风控态；
- 云端真机的传统玩家（云手机农场）是给人用的 GUI 产品，不是给 Agent 用的 API；
- 而纯 AI Agent 走 GUI 操作时，一旦流程稳定，每次都用 VLM 看图决策是纯粹的浪费。

## 旧范式 vs 新范式
- **旧做法**：iOS Simulator / Android Emulator 上跑自编译 app 做自动化；或云手机（面向人类的多开/挂机产品）；或纯 Agent 看图点击，永不收敛。
- **新范式**：**真机 + 双模路由**——流程已知时跑确定性 `phone.*` 脚本（快、可复现、低成本），界面变化时回退到 AI Agent；两端都从同一套端点（CLI / MCP / SDK）暴露，且把「已登录消费者状态」视为一等资产。

## 生产力影响 (How)
- 把「移动端 E2E / 回归测试」从 mock 迁移到真机真 app，覆盖到风控、支付、推送这些模拟器永远测不到的面；
- 把 Agent 的移动端任务变成**可计价的算力**：$2.95 跑完 116 个 AndroidWorld 任务，中位 48.2 秒/任务 —— Agent 移动操作的边际成本第一次被公开标定；
- 主动记录声明边界：本地 CLI **默认不录屏**，只有传 `--record` 才落 `recording.mp4` + `steps.json` 到本机；且**开源 CLI/本地 runner 尚未跑过该 benchmark**（跑分的是 2026-11-09 的生产构建）——把「哪个东西被测量过」讲得很清楚。

## 采用成本
- 本地 Android：一条 `npx lusor-ai`，零账号、零 Mac；
- 本地 iPhone：需要 Mac + Xcode（一定程度锁定在 macOS）；
- 云真机：$40/月/台，需账号 + 套餐；
- 学习曲线：中低（SDK/CLI/MCP 三入口，有 `llms.txt` 与 `skills add` 一键装技能）。

## 采用案例
- AndroidWorld 基准：116/116（Mobilerun grader）/ 114/116（Google 原 grader），中位 48.2s，总模型成本 $2.95；
- 跨 7 个 harness 的即插即用：Claude、ChatGPT、Cursor、Codex、Grok、Hermes、Pi；
- `npx skills add lusor-ai/lusor` 把 Lusor 自身分发作 agent skill 包。

## 风险/局限
- 「真机 + 已登录消费者状态」踩在**服务条款与账号合规**的灰区：Claude Desktop 的 Umber Finch 事件已表明厂商把 Agent 自动化/账号农场当作对抗目标；
- 云端真机的合规性取决于实际使用地域与用途，风控对抗会持续升级；
- 高分口径由**未开源的生产构建**取得，开源代码路径的等价性待独立复现（作者已自行声明）；
- iOS 侧强依赖 Mac/Xcode，横向扩展到 Windows 开发者受限。

## 核心线索
- GitHub：https://github.com/lusor-ai/lusor
- 首发来源：GitHub Trending TypeScript 日榜（2026-12-29 抓取，+920 stars today）
- 发布时间：仓库创建 2026-10-01（首次观测 trending 2026-12-29）
- 当前状态：活跃（`pushed_at` 2026-12-29，2,734★ / 407 fork / 16 open issues / MIT）
- 关联记录：MEMORY 中的 "Phone Harness — 真实手机即 Agent 端点（无 root/无越狱/零安装）" 为**设备本地 harness** 视角；Lusor 的差异化轴是**云端规模化的真机 farm + 确定性脚本/AI 回退双模 + 公开标价**（避免重复计数，按新轴记录）
