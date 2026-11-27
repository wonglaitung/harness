# Mason — Agent-Scoped Columnar Read Replica（Agent 专属凭证即数据边界）

## 技术定义 (What)
Mason 是一个可直接替换 Postgres 读副本的单进程（Node.js）服务：把 Postgres 的表按需同步进 DuckDB 列存引擎，并把 PG 查询在途改写为 DuckDB 最快形式，但对用户保持 Postgres 的语法与行为语义（而不是 DuckDB 语义）。关键差异是它的权限模型围绕 Agent 设计——每个 Agent（或工具、客户）分配独立登录，角色决定可见的表/列，行级安全沿外键自动传播到关联表，每条查询都记录谁跑的、SQL、耗时、以及被拒绝时的修复建议；内置 MCP server。

## 行业痛点 (Why)
Agent 需要读数据才能干活，但把生产主库凭证交给 Agent 等于把全库暴露给一个可能被提示注入的东西。传统读副本只能解决性能，解决不了「哪个 Agent 能看哪些行」；而分析型查询跑在主库上又会拖垮线上业务。

## 旧范式 vs 新范式
- **旧做法**：给 Agent 一个数据库连接串（往往是只读但仍全库可见），靠上层代码或 prompt 约束它「只查自己的数据」；分析查询直接压主库，或用物化视图/离线数仓人工搭管道。
- **新做法**：把「数据访问边界」下沉到副本内核：一个 Agent = 一个数据库用户 = 一组表/列/行权限 = 一条带拒绝原因的可审计查询流。副本本身用列存做分析加速，且刻意选择「保 Postgres 语义」而非「保 DuckDB 语义」，让已有 PG 查询可以无改写迁移。Agent 通过 MCP 接入，看不到角色之外的东西。

## 生产力影响 (How)
官方基准（AWS m7g.xlarge, 4vCPU/16GiB）：1000 万行 count-by-status 从 21.7s → 0.26s（84×），1 亿行单客户端从 216s → 0.46s（467×）；带 join 的月度营收 10M 行 16×、100M 行 50×。代价是点查变慢（主键查询 2.8–6× slower），因此定位明确：面向仪表盘、报表、Agent 聚合查询，而非事务型点查。对开发者最实际的价值是——可以放心把一个数据库端点交给 Agent，而不必先造一套代理网关。

## 采用成本
npm 全局安装 + 三条命令（init / add 表 / start）即可跑通，本地首次同步后即得连接串；自托管 Apache-2.0，也有 Cloud 免费层。学习成本主要是「哪些查询会变慢」的取舍判断。风险：beta 期功能仍在扩展；同步方式（on demand / polling / logical replication）需要按表设计；对强一致性要求的读场景不适用。

## 核心线索
- GitHub：https://github.com/embeddable-hq/mason-data
- 来源：https://masondata.ai/
- 发布时间：2026-11-27
