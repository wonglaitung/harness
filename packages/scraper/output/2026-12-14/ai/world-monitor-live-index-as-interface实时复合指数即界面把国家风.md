# World Monitor — Live Index as Interface（实时复合指数即界面：把「国家风险」做成可复算的开放数据产品与 MCP 端点）

## 技术定义 (What)
World Monitor（koala73）是一个开源实时全球态势感知仪表盘，核心产物是 **Country Instability Index (CII)**：对 31 个 Tier-1 国家给出实时 CII v14 分数、分级与 24 小时近似移动方向，由军事、经济、灾害、升级信号等多流数据交叉相关合成。资讯被 AI 合成为简报，双地图引擎（globe.gl 3D 球 + deck.gl WebGL 平面图）共享同一图层目录。同一套数据通过 REST API、MCP server（worldmonitor.app/mcp）、CLI、终端 TUI、6 种站点变体（world/tech/finance/commodity/happy/energy）以及 Python/Node/Ruby/Go/Rust SDK 暴露，支持 Ollama 本地全离线运行、无需 API key。

## 行业痛点 (Why)
风险与地缘情报长期被锁在付费终端（Bloomberg、Stratfor 类）与分析师邮件里：结论不可复算、口径不透明、无法被 Agent 消费。团队想要「某国现在多不稳」，拿到的是一段叙述而不是一个可查询、可回溯、可接入流水线的数字。

## 旧范式 vs 新范式
- **旧做法**：情报 = 仪表盘截图 + 分析师结论。指数是黑箱，只在人类视网膜上存在，Agent 无法调用。
- **新做法**：指数即接口：CII 被同时发布为人类可看的实时面板、机器可调用的 MCP 工具、多语言 SDK 与终端仪表盘。同一口径在六种站点变体间复用，单一代码库出多产品。Agent 可以直接读取「某国风险分数 + 24h 移动」作为决策输入。

## 生产力影响 (How)
做跨境业务、供应链、航运、投资的研究者与 Agent 可把国家风险作为实时特征接入分析流水线，无需自建多源采集。终端 TUI + MCP 让「在 shell 里或 Agent 里问一句当前某国风险」变成一条命令。

## 采用成本
Web 版与终端版零门槛（`npx worldmonitor`，无需 API key），本地全离线可用 Ollama。自托管需部署多源采集与合成管线；AGPL v3 对闭源分叉有传染性约束。

## 核心线索
- GitHub：https://github.com/koala73/worldmonitor
- 来源：https://github.com/trending/typescript?since=daily
- 发布时间：2026-12-14
