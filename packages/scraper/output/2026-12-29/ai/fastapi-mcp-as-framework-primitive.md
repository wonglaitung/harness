# FastAPI `[mcp]` — MCP-as-Framework-Primitive

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | MCP 服务器不再是一个独立进程/独立仓库，而是**框架的一个路由命名空间**：`mcp = app.mcp()` → 自动挂载 `/mcp`（Streamable HTTP），`@mcp.tool` 装饰器复用函数 docstring 与类型注解自动生成工具 schema |
| 采用广度 | ☆☆☆☆/5 | 由 Web 框架生态最大流量入口（FastAPI 官方教程，非第三方插件）承载，底层接 FastMCP；此前 MCP 只能靠独立 `mcp run` 进程 |
| 时间新鲜 | ☆☆☆☆/5 | 2026-12 官方 tutorial 页面上线，HN 210 points |
| 社区热度 | ☆☆☆/5 | HN 210 points（对「框架文档一页」而言是异常高热度） |
| **总体判断** | ✅ | **新范式**（概念创新 + 采用广度 + 时间新鲜 + 社区共鸣，四项齐） |

## 技术定义 (What)
FastAPI 新增 `mcp` extra。`uv add "fastapi[standard,mcp]"` 之后，`mcp = app.mcp()` 会在同一应用里创建 FastMCP 服务器，`@mcp.tool` 装饰器把一个普通 Python 函数（含 docstring + 类型注解）发布为 Agent 可发现的工具。

关键设计：**同一个函数可以同时是 HTTP path operation 和 MCP tool**。加一行 `@app.get("/items/{item}/stock")`，这个函数就同时在 `/docs`（人类）与 MCP 客户端（Agent）两侧可见。

## 行业痛点 (Why)
此前把已有 Web 后端能力暴露给 Agent 是一条断链：需要 (1) 另起一个 MCP server 仓库/进程，(2) 手工重写一遍工具 schema，(3) 维护两份接口定义且必然漂移。而绝大多数企业的业务逻辑恰好都长在 FastAPI 上。

## 旧范式 vs 新范式
- **旧做法**：MCP 是一个独立的、与业务服务并列部署的协议进程，工具 schema 是手写的第二份真相源
- **新做法**：MCP 是框架的一个挂载点，工具定义**从已有函数签名与 docstring 派生**，与 HTTP 路由同源

## 生产力影响 (How)
存量 FastAPI 应用「加一个 extra + 一个装饰器」即可变成 Agent 可调用服务，工具 σχήμα 不再需要手写与同步。对 Agent 工具生态的关键意义：**MCP 服务器数量天花板从「有多少人愿意写独立 MCP 项目」变成了「有多少存量 Web 服务」**。

## 采用成本
几分钟。`uv add`、三行代码、`fastmcp list http://127.0.0.1:8000/mcp` 即可验证。无需新概念学习（FastMCP 底层不变）。

## 采用案例
- 官方示例：`get_stock(item: str) -> int` 同一个函数同时服务 `/items/plumbus/stock` 与 MCP tool
- 官方文档同时给出 FastMCP CLI 的 `list` / `call` 两种验证路径

## 风险/局限
- **官方明示的安全缺口**：默认「谁连上 MCP 端点谁就能调所有工具」；**FastAPI 的 dependencies（含全局依赖）不适用于 MCP 工具** —— 也就是说，HTTP 侧的鉴权援用不会自动保护工具侧。这是范式便利性带来的直接代价，也是 adopt 时最该先查的一条。
- 文档尚在 tutorial 级别，未见生产级鉴权/限流范式。

## 核心线索
- 官方教程：https://fastapi.tiangolo.com/tutorial/mcp/
- 首发来源：HN 210 points（"FastAPI now supports MCP (powered by FastMCP)"）
- 发布时间：2026-12
- 当前状态：活跃（官方文档页，FastAPI `[mcp]` extra 已发布）
