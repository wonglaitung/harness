# OmniRoute — Audited Quota Ledger（双口径额度账本）+ Stacked Token Compression

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | 把「免费额度总量」这个营销数字拆成**两条同时公布的口径**：目录加总 **~11.8B/月**（含已结束的 offer，即「免费额度目录算法」）vs **去重后真实可达 ~111M/月**（每个共享配额只计一次），并附 **审计日期 2026-12-04** 与「how we count」方法页；对需地区身份验证才开放的配额（ModelScope，+~7M）**单独列出、永不并入真实数字**。配套 **RTK + Caveman 两层压缩串联**（15–95%，均值 ~89%） |
| 采用广度 | ☆☆☆/5 | 412 家 provider / 130+ 有免费档 / 284 个免费模型 / 22 种路由策略，单一 OpenAI 兼容端点；可接 Claude Code、Codex、Cursor、Cline、Copilot |
| 时间新鲜 | ☆☆☆☆/5 | 2026-12 在 GitHub TypeScript daily trending（+221 stars），目录与徽章按日/审计日刷新 |
| 社区热度 | ☆☆☆/5 | 项目自建 Trendshift / star-history / olud.ai 排名徽章，并公布「按 stars 的前五开源 LLM 网关」榜单；Trendshift #23589 |
| **总体判断** | ✅ | **新范式（ai.infra：额度作为一等资源 + 可审计的计数纪律）** |

## 技术定义 (What)

OmniRoute 是一个「免费层聚合网关」。它的范式价值不在「聚合」本身，而在**如何诚实地报告聚合结果**：

- **双口径账本（Dual-Figure Quota Ledger）**：同一份数据同时给出「目录加总」（被打高分的一方惯用，含已结束 offer）和「去重真实值」（每个共享配额只算一次，单账户每 provider 合计）。README 明确写：**"We publish what the catalog computes, never a rounded-up best case."**（我们发布目录算出来的数，绝不发布向上取整的最好情况）
- **口径隔离**：需地区身份核验才开放的免费档（+~7M）单独展示，**永不进入真实数字**；signup credits 与无 token 上限的免费 provider 也分开展示，不并入总量。
- **可漂移性声明**：明说数字**双向移动**——provider 结束免费档就下降、新档上线就上升，并用 animated 图呈现，附 `/dashboard/free-tiers` 实时已用/剩余。
- **层次化 token 压缩**：RTK 与 Caveman 两层**串联**（不是二选一），宣称同质量下省 15–95%、均值 ~89%。
- **配额感知回退（Quota-Aware Fallback）**：22 种路由策略 + 缓存 + 加密 key。

## 行业痛点 (Why)

免费层聚合这一类工具长期靠**虚高的总额**获客：「11.8B 免费 token」这种数字来自把每个 provider 的 marketing credit 逐行相加，其中大量是**共享配额**（算多次）、**已过期 offer**、**需地区身份验证才可见**的额度。开发者接手后实际可用量可能低一到两个数量级，于是「按额度规划」的一切工程决策都建立在错的基数上。缺的不是更多 provider，而是**一个可以被审计的计数方法**。

## 旧范式 vs 新范式

- **旧做法**：报一个尽可能大的免费额度总数（目录逐行相加、含已结束 offer、共享配额重复计），付费目录（$19/年–$49 买断）售卖「实时数据」。
- **新做法**：同一份目录同时给出「营销口径」与「去重真实口径」，标注审计日期，把无法普遍兑现的额度（地区核验、signup credit、无上限档）**隔离在真实数字之外**，并公开计数文档与实时配额看板；一切免费、无付费墙。

## 生产力影响 (How)

- 让「我有多少额度可用」从营销话术变成可规划的工程输入：真实基数 ~111M/月（单账户每 provider 一次）才是排产依据。
- 22 种路由 + 配额感知回退 + 自行叠放的两层压缩，能在额度耗尽时不中断编码会话。
- 对做 gateway/路由类产品的团队，这是「**双口径披露**」的可复用模板：任何汇总类指标都可以这样给出（naive sum + deduplicated truth + 审计日 + 隔离项）。

## 采用成本

- 时间：需自行注册各家 provider 并取凭据（项目明确「bring your own accounts」，不是 token 赠予）。
- 维护：需跟随目录漂移（审计日 2026-12-04），provider 条款各异，需自行合规核对。
- 金钱：MIT 开源免费，但底层仍是各 provider 自己的限额与条款。

## 核心线索

- GitHub：https://github.com/cheaper-inference/OmniRoute
- 站点：https://omniroute.online
- 计数方法：docs/reference/FREE_TIERS.md#how-we-count
- 实时看板：/dashboard/free-tiers
- 首发来源：GitHub Trending（typescript, daily, 2026-12-07）
- 当前状态：活跃（当日 +221 stars，MIT）

## 风险 / 局限

- 「免费」依赖第三方免费档的存续与条款，随时可能失效；README 亦自认数字会双向漂移。
- 描述与 README 数字不一致（Trending 描述写 423 providers / 66 有免费档，README 写 412 / 130+），说明目录仍在高频变动。
- 重度的社区徽章与自建榜单（并列「前五网关」排名图）带有营销成分，与它自己倡导的「不向上取整」纪律存在张力，需读者自行折价。
- 与 FreeLLMAPI（免费层聚合即容量池）、MOAT（会员制批发 token）同属一类，创新点在披露纪律而非聚合机制。
