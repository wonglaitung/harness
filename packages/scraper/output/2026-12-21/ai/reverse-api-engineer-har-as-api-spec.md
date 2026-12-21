# Reverse API Engineer — HAR-as-API-Spec（流量捕获即客户端规格）

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | 把「一次真实的浏览器会话」立为 API 的规格来源：浏览器捕获 → HAR 文件 → 模型读流量 → 直接生成**类型化客户端**（Python/JS/TS/Go/Java/C#/PHP/Ruby/C/PowerShell 十语言）。中间没有人写的文档、没有 OpenAPI 描述、没有手抄 cURL |
| 采用广度 | ☆☆/5 | 以 skill 形式分发（`npx skills add kalil0321/reverse-api-engineer`），可被 Claude Code / Codex / Cursor / OpenCode 驱动；下游集成证据尚少 |
| 时间新鲜 | ☆☆☆☆/5 | 2026-12 仍在 GitHub Python trending（**277 stars today**），MIT，v0.x 早期 |
| 社区热度 | ☆☆☆/5 | GitHub trending 高位 + Greptile 徽章背书；尚无 HN 大分帖 |
| **总体判断** | ✅ | **新范式（Capture-as-Spec：把「捕获」而不是「文档」当规格）** |

## 技术定义 (What)

给定一个网站和一句目标（例如「抓取 Apple 所有职位」），浏览器访问该站（人工驾驶或 Agent 自主驾驶），**网络流量被完整捕获为 HAR**；配置的模型阅读这份流量，直接写出一个可运行的 typed API client，附带 README 与 example_usage。三种模式：`manual`（人开浏览器，AI 只负责生成）、`agent`（AI 自主驾驶捕获，默认）、`engineer`（对已有 capture 重跑生成，可迭代修客户端）。

## 行业痛点 (Why)

「网站没有公开 API」是数据获取的常态。旧路径是三件套：打开 DevTools → 抄 cURL → 手工拼客户端，全靠人肉且不可复算。而 spec-first 路线（先写 OpenAPI 再生成客户端）在**逆向场景失效——规格本身不存在，需要从行为里推断**。

## 旧范式 vs 新范式

- **旧做法**：DevTools 手抄 cURL → 逐条命中 → 手写 client；或让 Agent 现写一次性爬虫脚本（不可复用、不入类型系统）。
- **新做法**：**捕获即规格**。HAR 成为持久化中间制品（可回放、可 diff、可重跑生成），客户端是这份捕获的编译产物；`engineer <run_id>` 允许对同一次捕获反复重生成，捕获与生成成本解耦。

## 生产力影响 (How)

把「逆向一个网站的 API」从半小时的人肉工作压到一次浏览器会话。对 Agent 开发者更关键的是：**生成的客户端是源码**，可被 Agent 继续阅读、修改、类型检查，而不是一次性脚本。

## 采用成本

- 时间：`uv tool install reverse-api-engineer`，agent 模式无需额外 Python 依赖（走 `npx` 启动的 browser MCP / Vercel agent-browser CLI）。
- 学习曲线：Shift+Tab 切 3 个模式即可；平台限制（不支持 Intel macOS / 32-bit Windows）。
- 成本：模型按流量大小计费；`chrome-mcp` 模式使用你自己 Chrome 的登录态（含风险）。

## 采用案例

- Steam 榜单页 → typed 客户端（README 官方演示）
- Airbnb 搜索 → Python 客户端，返回 18 条纽约房源含价格与评分（RAE Desktop 演示）

## 风险/局限

- **合规边界**：让 Agent 自主逆向抓取需确权；`chrome-mcp` 借用户真实会话/ cookie，权限面很大。
- `chrome-mcp` 模式不落 HAR，因此 `engineer` 重跑生成不适用。
- 生成质量依赖模型对 HAR 的阅读能力；分页/鉴权/A-B 变体可能漏捕获。
- 单人项目（kalil0321），属早期试验阶段。

## 核心线索

- GitHub：https://github.com/kalil0321/reverse-api-engineer
- 首发来源：GitHub Python Trending（2026-12-21，277 stars today）
- 发布时间：2026-12（<1 月）
- 当前状态：活跃 / 试验中
