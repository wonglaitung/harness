# Assert — Behavioral-Diff as the Review Unit

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | 提出「behavioral diff（行为差异）」替代「textual diff」作为评审对象；并明确「PR 而非 agent session 是事实来源」 |
| 采用广度 | ☆☆☆/5 | 与 No AI Slop Manifesto 第 17 条呼应；liaison 于当天的 Formal Methods Theater（评审要真的理解，而不是看起来在验证） |
| 时间新鲜 | ☆☆☆☆☆/5 | 2026-12 首发（Show HN 10 小时前） |
| 社区热度 | ☆☆☆/5 | Show HN 58 points / 42 comments（已超 Show HN 门槛，讨论密度高于分数） |
| **总体判断** | ✅ | **新范式（观察中→新范式边缘）** |

## 技术定义 (What)

Assert 主张重排「理解」与「产出」的顺序：agent 让写代码比读代码便宜一个数量级后，瓶颈从 writing 移到 reviewing。它给出的具体手势是：

1. **先评审产品，再读代码** —— 交给你的是可交互的**预览件**，而不是 diff；
2. **委派而非微观管理** —— 异步发起，把 **PR（而非 agent session）** 当作事实来源；
3. **让评审更严格而不是更松** —— 代码越便宜，理解与验证越重要。

技术上它要造的是一个 **behavioral diff**：用 computer-use agent 自己跑一遍改动后的界面行为，产出可分享的**行为差异件**（shareable preview，含交互页、before/after 视频、可交互组件），而不是让人去读文本 diff。署名方式是把 preview 当**评审件**（`app.assert.dev/s/...` 链接即可评审）。

## 行业痛点 (Why)

As coding agents 变强，人类评审时间被拉满：review 变成瓶颈、PR backlog 膨胀，于是一部分团队干脆**砍掉人工评审**。但 Assert 的论点是「评审从来不止关于代码」——一次 review 里混着 **Product（什么该被搜索、怎么排序）/ Design（结果长什么样、为空时怎么办）/ Engineering（多快返回、部分匹配怎么算）** 三层判断，agent 抓 bug 的能力提升只让第一层「抓 bug」变得不重要，另外两层价值仍在。砍掉评审=丢掉产品判断。

## 旧范式 vs 新范式

- **旧做法**：checkout 分支本地跑（切分支、迁数据库、造测试数据，且把非工程师排除在评审外）；或「每个 PR 一个 preview 部署」（要养基础设施与代表性测试数据）；或云端 agent 起 dev server + 内嵌浏览器/端口转发。
- **新做法**：**behavioral diff 作为评审单位** —— 由 computer-use agent 生成可交互的行为差异预览，评审对象是「行为变了什么」，源码 diff 降为查证用的底层真源。

## 生产力影响 (How)

- 评审者从「读 10k 行 diff」改成「点一下看行为」，单次评审的时间成本与门槛同时下降。
- **非工程师（产品、设计）回到评审环节** —— 他们本来就有权对 Product/Design 层做判断，却被 diff 挡在门外。
- 与云端沙箱预览的差别：Assert 论证「show, don't tell」还不够，还要**把行为差异变成可比对、可分享的制品**。

## 采用成本

- 需要接入（`assert.dev/download`，桌面端优先；官方明说手机体验不佳）。
- 团队需接受「PR 是事实来源、agent session 不是」这一流程重写。
- 预览件本身要能代表真实数据，测试数据/迁移仍需工程投入。

## 采用案例

- **评审自己（dogfooding）**：Assert 仓库的改动在 Assert 里评审。
- 例 1：把已解决会话批量移到新状态 —— before/after 视频。
- 例 2：让视频速度菜单可滚动 —— 可交互组件。
- 例 3：在 session 加载前修复 agent 逻辑 —— 交互页预览，且 agent 用 computer-use 自行验证。

## 风险/局限

- 行为预览**不等于正确性**：它展示「看起来变了什么」，不能证明「没有其他东西被改坏」——需要与同日另一条主线（Formal Methods Theater / 验证剧场）配合读，警惕把「看过了」当成「验证过了」。
- 预览部署与测试数据仍是成本（Vercel 路线的问题未完全消失）。
- 「砍掉人工评审」在部分项目仍可能是对的；Assert 的适用边界是「产品有差异化」的团队。

## 核心线索

- Show HN：https://news.ycombinator.com/item?id=50957838 （58 points / 42 comments，10 小时前）
- 方法论文章：https://assert.dev/writing/new-way-of-reviewing-software
- 下载：https://assert.dev/download
- 发布时间：2026-12
- 当前状态：**活跃（早期）**
