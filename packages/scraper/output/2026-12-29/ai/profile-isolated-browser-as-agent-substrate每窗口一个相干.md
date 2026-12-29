# Profile-Isolated Browser as Agent Substrate（每窗口一个相干指纹，即 Agent 的隔离原语）

## 技术定义 (What)
Moltskin 是基于 patched Chromium 159 的本地优先反检测指纹浏览器，10 个正交 C++ 内核补丁（41/41 原生能力探针通过）让每个窗口拥有独立的、内部相干的 OS/GPU/屏幕/字体/Canvas/WebAudio 指纹、Cookie 与代理。核心新意不在「多账号防关联」，而在于把它重新定位成 Agent 的基础设施：给 Claude Code / Codex / Cursor / Antigravity / Playwright 提供 profile 隔离的浏览器，配 moltskin-mcp、moltskin-browser CLI、3 行 CDP 接入，并对敏感动作加人工审批门。另带「零 GUI 安装」路径——把 AI_QUICKSTART.md 喂给 Agent 让它自己装内核与守护进程。

## 行业痛点 (Why)
Agent 用浏览器时，所有任务共享一个浏览器 profile → 登录态、Cookie、指纹互相污染，多任务并行会互相打架；同时 Agent 的长时自动化本身对目标站点就是「可疑流量」。传统反检测浏览器是给人用的 GUI 产品，没有 Agent 原生接口。

## 旧范式 vs 新范式
- **旧做法**：Agent 浏览器自动化 = 单个 Chrome profile + headless + 一次性脚本；隔离靠容器/VM；指纹问题由用户自己想办法（或不认为是个问题）。
- **新做法**：「每任务一个相干指纹 profile」成为 Agent 编排的调度维度：窗口 = 隔离单元，代理/时区/语言/指纹作为 profile 属性一起装卸，Agent 以 CLI/MCP 方式按需领取 profile。附带两个可迁移手法：①「相干随机」——硬件采样无放回，避免指纹自相矛盾；②能力探针自证（41/41 native capability probes）把「补丁是否生效」变成可验证读数。

## 生产力影响 (How)
对需要真实登录态大规模并行的 Agent 团队（电商、社媒、爬取、跨账号运营）：profile 隔离从「自己写容器编排」变成「一行 CLI 领一个窗口」，且带代理池链式串联、Exit-IP 重复告警、时区自动对齐。本地 FastAPI 守护进程 + MIT 许可，可自己跑。风险面：反检测工具的合规边界需自行判断。

## 采用成本
下载预编译内核 + 本地守护进程（提供 Zero-GUI 的 Agent 自安装路径）；Discord / linux.do 社区支撑；MIT 许可。学习曲线主要在于理解 profile 与代理的绑定关系。

## 核心线索
- GitHub：https://github.com/yushui2022/Moltskin-Browser
- 来源：https://github.com/yushui2022/Moltskin-Browser
- 发布时间：2026-12-29
