# Alexandria（Firecrawl）— Provider Exchange

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | 明确新术语与分层：**provider**（供数据方）与 **tool**（Agent 可要求该方做的一件事）二分；外加 tools / providers / benchmarks / rankings / datasets 五个公开面。把「数据源」重构为「可发现、可比较、可结算、可分账」的工具市场 |
| 采用广度 | ☆☆☆/5 | 目录内已有 54+ 工具分类、单类最多 40 个 provider（company enrichment）；已接入 Apollo / Fiscal.ai / Benzinga / Particle / Wikimedia Enterprise / SEC EDGAR / FRED / PubMed / ClinicalTrials.gov / FDA / 专利局。但均为「供给侧接入」，尚无第三方 Agent 框架把它当默认数据层 |
| 时间新鲜 | ☆☆☆☆/5 | Firecrawl 近期新发布的独立产品面（alexandria.firecrawl.dev），2026-12 期间仍处于「skills 即将上线 / 自助上架 coming」的扩张期 |
| 社区热度 | ☆☆/5 | GitHub firecrawl 当日 +966 stars 居 TypeScript trending 首位，但热度来自 Firecrawl 本体；Alexandria 本身尚无 HN 独立讨论帖 |
| **总体判断** | ✅ | **新范式（供给侧已成型，Agent 侧采纳待观察）** |

## 技术定义 (What)

Alexandria 是 Firecrawl 的「数据源库」层。它把两类东西统一成 Agent 可调用的工具：

- **商业数据方**：Apollo、Fiscal.ai、Benzinga、Particle、Wikimedia Enterprise 等
- **公共源头**：SEC EDGAR、FRED、PubMed、ClinicalTrials.gov、FDA、专利局，以及 Firecrawl 自建的约 3000 万页美国政府文档索引和 4000 万+ 论文摘要索引

每个 provider 有一个公开页面，列出它的全部 tool、示例返回、可直接复制的代码。Agent 的调用是四段式：

1. **Look it up（免费）** — 用自然语言描述需求，拿到匹配的工具清单
2. **Read the card（免费）** — 看这个工具需要什么、返回什么、花多少 credits
3. **Check it out（按标价）** — 调用，拿结构化结果 + 确切消耗的 credits
4. **Leave a note（可选）** — 若结果缺东西，20 分钟内反馈可退还 credit（有每日上限）

## 行业痛点 (Why)

Agent 需要的大量事实**本来就在源头存在**：公司财报、药品 FDA 标签、法院判决书。但每个源头都有自己的账号、定价、格式——查一家公司可能要接四个 API、付五张账单、解析五套结构。

于是行业默认解法退化成「让 Agent 去抓网页再从 HTML 反推」。这条路径脆弱且昂贵：要解析、站点改版就崩、拿不到真实数字。

反方向的「先把数据 ETL 进仓库」也不对：仓库按计划复制数据，适合看板，不适合「Agent 此刻要问的那一条」，答案不新鲜。

## 旧范式 vs 新范式

- **旧做法（自己接）**：五个数据源 → 五个账号+五张账单+五种格式；或用五个 MCP server → 依然是五个账号、五张账单、五种格式
- **旧做法（抓网页）**：scrape → 解析 HTML → 反推事实，站点改版即失效
- **旧做法（仓库）**：按计划 ETL 复制，适合看板不适合即时提问
- **新做法（Alexandria）**：一个 Firecrawl key → 一次「描述需求」→ 读工具卡看价 → 按次调用 → 拿命名字段 + 真实数字 + 原文链接；scrape 降级为 fallback

## 生产力影响 (How)

1. **集成成本坍缩**：N 个账号 / N 张账单 / N 种格式 → 一 key、一种调用方式、一处查找。
2. **支出前可见性**：工具卡把「需要什么 / 返回什么 / 花多少钱」前置。这是 Agent 自主花钱的必要前提——没有这一步，Agent 的经济行为只能事后对账。
3. **provider 选择变成可路由的**：公开成功率、延迟、成本，每类目都有排名（如 people search 质量 97.7 / 489ms 由 BlitzAPI 持有）。Agent 不必凭经验猜该调哪家。
4. **量化证据**：845 任务盲测中，带 Alexandria 的 Agent 答案质量比同款 Agent + 内置 web 工具高 21%。
5. **供给端有了分发渠道**：提供方按其数据被使用次数获得分账（Firecrawl 代替 Agent 侧付费），并计划开放自助上架。

## 采用成本

- **接口**：≈0。已经是 Firecrawl 插件 / MCP 用户的话「你已经有 Alexandria」，不需新账号。
- **金钱**：按次标价且公开。Apollo 人员搜索免费、Particle 公司查询 5 credits、Fiscal.ai 利润表 15 credits；Free 计划 1000 credits/月；政府与论文索引每天每索引 1000 次免费。
- **学习曲线**：真正成本在**改写工作流**——把「让 Agent 上网搜」改成「先查有没有源头工具」。这是习惯迁移，不是集成迁移。
- **合规开销**：某些 provider 有自己的条款，需要管理员接受时 Alexandria 会停下并把链接交回给人，Agent 不会替你同意。

## 采用案例

- **Firecrawl 自有 Agent**：开启 `exchange` 后，Agent 可自行挑选 provider 而无需人工指定。
- **Agent 侧落地形态**：API / SDK / CLI / MCP server / Firecrawl 的 ChatGPT、Claude、Claude Code、Codex 插件——同一套工具目录跨这些端点通用。
- **skills（即将上线）**：把工具链成配方（例如「找出某公司赞助过哪些播客，再检查其流量是否变化」），Agent 可编写并共享自己的 skill。

## 风险/局限

- **单点中介风险**：一个 key 打通全部 = 一个中介掌握全部账单与调用记录，议价权与可替换性都下降。这是「中介原则」在数据侧的另一面。
- **分账不透明**：目前只有「我们按使用付给提供方」，无公开分成比例与结算周期，供给方难以核算收益。
- **质量基准自评**：benchmarks 与 21% 提升均由 Firecrawl 自家发布，缺独立复现。
- **社区验证缺失**：Alexandria 本身尚无 HN / 第三方框架层面的独立讨论，采纳广度目前只体现为「供给侧接入数」而非「需求侧默认选择」。
- **工具目录会老化**：provider 的成功率/延迟随其自身服务波动，若卡面数据不实时刷新，Agent 会按过期信息路由。

## 核心线索

- 产品入口：https://alexandria.firecrawl.dev/
- 概念页：https://alexandria.firecrawl.dev/what-is-alexandria
- 基准/排序：https://alexandria.firecrawl.dev/benchmarks ｜ /rankings
- 代码仓：https://github.com/firecrawl/firecrawl（Firecrawl Local / 自托管 / SDK）
- 发现来源：GitHub Trending TypeScript（2026-12-04，firecrawl 当日 +966 stars 居首）
- 当前状态：活跃扩张中（skills 即将上线、自助上架未开放）
