# CodeGraph — Freshness-as-Invariant Code Graph（索引新鲜度即不变量）

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆/5 | 把「索引永不陈旧」从使用者的纪律升级为**产品不变量**：`init` 建图后默认开启文件监听，随 agent 编辑、增删文件实时增量更新，「nothing to re-run」。附加：framework-aware routes（框架感知的路由/端点还原）、混合 iOS/React Native/Expo 跨语言 bridging、公开实测跨文件覆盖率章节 |
| 采用广度 | ☆☆☆/5 | 以 MCP server 形式一次性适配 19 个编码 Agent（Claude Code / Cursor / Codex / opencode / Hermes / Gemini / Antigravity / Kiro / Copilot / IBM Bob / Factory Droid / Windsurf / Qwen Code / DeepSeek Harness / Grok Build / Kimi Code / Qoder / Pi）；npm + 独立 bundle 双发行，签名 & attested 构建 |
| 时间新鲜 | ☆☆☆☆/5 | 当前 trending 项目，产品化程度已高（upgrade/uninstall/uninit 全生命周期），平台版仍在 waitlist |
| 社区热度 | ☆☆☆/5 | trending 当日 99 stars today，有独立站点与 X 账号运营；尚无明显独立第三方评估 |
| **总体判断** | ✅ | **新范式（弱形态）**：概念创新 + 采用广度 + 时间新鲜三项同时成立；扣分点在「代码图谱」赛道已有同类（code-review-graph 等），其真正的差异化是新鲜度保证 |

## 技术定义 (What)

一个 Rust 内核的本地代码图谱：`codegraph init` 一步完成 `.codegraph/` 目录创建与全量建图；此后守护进程 watch 工作区，**每次文件变更都增量更新图**。Agent 通过 MCP 只读地查询这张图（调用点、被调用点、框架路由、跨语言桥接关系），拿到的永远是当前工作区的结构，而不是某个历史快照。

## 行业痛点 (Why)

编码 Agent 的代码理解工具几乎都是**快照式**的：建一次索引（或每次现算 grep），然后在随后几小时的编辑里逐渐落后于真实工作区。后果是隐性的——不是「报错」，而是**过时上下文被当真**：Agent 沿已改名的函数找调用点、按已删除的路由组织改动，表现为"幻觉"但其实是"旧数据"。

现有缓解手段全靠人：记得 rebuild、写 hook、或在提示里喊"先重新索引"。

## 旧范式 vs 新范式

- **旧做法**：pre-index（快照）→ 手动/定时 rebuild；或放弃索引，每次让 Agent 现场 grep/embedding 检索（贵且不准）。
- **新做法**：**索引是活的基础设施**，与文件系统同频演化；「陈旧」不是运维问题，而是产品必须消除的状态。用法上从「agent 调用一个查询工具」变成「agent 读取一个始终正确的事实源」。

## 生产力影响 (How)

- 减少 tool calls 与 token 消耗（项目自述的核心卖点），但真正的收益是**降低"基于过期结构做修改"的返工**；
- 19 个 Agent 一次 `install` 全接线 + 一次 `uninstall` 全清除 → 多 harness 切换的迁移成本趋近于零；
- `upgrade` 后会警告「索引由旧版本构建」，把索引版本与工具版本绑定，避免二进制-数据漂移。

## 采用成本

低。一条 curl/irm 安装（无需预装 Node，自带运行时），`codegraph install` 接线，`codegraph init` 建图；纯本地运行、MIT。成本主要是首次建图时间与磁盘。

## 采用案例

- 单人多 harness 用户：同一份 `.codegraph/` 被 Claude Code、Cursor、Codex 共用，结构认知一致；
- 大型跨语言仓库（含 iOS/React Native/Expo 混合桥接）：靠 framework-aware routes 还原「URL → handler」这类跨文件隐式关系，属于纯 grep 无法覆盖的部分。

## 风险/局限

- **赛道重叠**：与既有 code-graph / blast-radius 类项目概念相近，差异点集中在「新鲜度保证」与发行工程，容易被视为同类替代品而非新范式；
- watch 驱动意味着常驻开销：超大 monorepo 上的增量重建性能需实测；
- 图查询的「正确」依赖解析质量，跨语言/动态语言边界的漏边会被误读为"没有调用者"；
- 平台版（PR 影响面分析）在 waitlist 中，当前开源形态是单机图查询，不含 CI 侧判断。

## 核心线索

- GitHub：https://github.com/colbymchenry/codegraph
- 文档：https://colbymchenry.github.io/codegraph/
- npm：`@colbymchenry/codegraph`
- 首发来源：GitHub Trending（TypeScript, daily，99 stars today）
- 当前状态：活跃（功能成熟，生态早期）
