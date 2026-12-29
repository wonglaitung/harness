# DeClaude — Accountability Ledger as Community Infrastructure

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | 把「退出某厂商」这件事产品化为一套**结构化问责台账**（Accountability Tracker）：字段化 `Topic / Product / Plan / Evidence / Status / Since`，每条记录强制绑定证据链接与日期，并区分「Official（官方）/ Reported（用户报告）/ Community action（社区行动）」三种证据等级。同时配「迁移工具链」：取消订阅指南、数据导出指南、团队席位申索、替代品对照 |
| 采用广度 | ☆☆☆/5 | HN 1394 points（本轮最高分 AI 相关帖）；已成为第三方取证项目的归档宿主（Umber Finch 的 developer checks 分区落在该站）；RSS feed + 多分区导航（Timeline / Alternatives / Guides / Developers） |
| 时间新鲜 | ☆☆☆☆☆/5 | 2026-12 当月建站，最后复核日期 2026-12-22 UTC |
| 社区热度 | ☆☆☆☆☆/5 | HN 1394 points，且与 Umber Finch（779 pts）、Fraude（454 pts）、"Anthropic is stealing researchers' work"（1897 pts）形成同日话题簇 |
| **总体判断** | ✅ | **新范式** |

## 技术定义 (What)

一个独立社区维护的追踪站：把针对单一厂商（Anthropic）的所有争议事件，按其**可验证状态**登记成一张可搜索的台账。每条 entry 有证据等级（Official / Reported / Community）、产品与套餐归属（Pro/Max/Opus/Sonnet）、以及「Since」时间戳；每个月做一次 review 并标注 review 日期。

## 行业痛点 (Why)

厂商政策的变更、账号封禁、开发者误伤分散在 changelog、Twitter、support 文章、HN 评论里。受影响的人无法判断「我遇到的问题是不是普遍现象」，也无法知道「该先做什么」。同时「厂商说已修复」与「用户说还在发生」两个信息流永远对不齐。

## 旧范式 vs 新范式

- **旧做法**：HN 帖子 + Twitter 吐槽 + 各自写博客。信息碎片化、无字段、无证据等级、无复核时间、三天沉底。
- **新做法**：**台账化 + 证据分级 + 固定复核周期**。争论被转成「带日期、带来源链接、带状态」的结构化记录；不可证实的主张被降级为 Reported 并标注未确认；每条记录给出「第一步该做什么」的具体操作。

## 生产力影响 (How)

给「用户侧问责」提供了一个可复用的信息架构模板：任何厂商争议都可以用同一套字段登记、按证据等级排序、按月复核。对开发者最直接的价值是**决策路径**——「先查登录/版本/发票，再查 API 变更，再考虑迁移」被写成 checklist，而不是靠论坛搜索。

## 采用成本

极低（读者零成本）。维护方需承担采编与复核成本，作者已公示 editorial-transparency 与 methods 页面。

## 采用案例

- 开发者分区记录了 Sonnet 5.6 API 400 的 workaround（`thinking.type=between_tools` → `adaptive`），并指向 4 个官方文档链接
- 社区行动分区记录了 Fraude 采用 MITNC-1.0 的 commit 与条款依据（Section 2(c)）
- 为 Umber Finch 这类独立取证脚本提供归档分区

## 风险/局限

- 站点为单一厂商针对性内容，**存在立场偏置风险**（作者已用证据等级与「AI-assisted summaries」声明部分对冲）
- 「AI 生成的摘要」本身引入二次错误风险（站点已声明 Dates refer to the original sources）
- 台账时效取决于维护者投入，长期停更后会成为过期信息源

## 核心线索

- 主站：https://de-claude.net/
- 台账：https://de-claude.net/accountability
- 首发来源：HN 1394 points（2026-12-29 抓取）
- 发布时间：2026-12，复核日 2026-12-22
- 当前状态：活跃
