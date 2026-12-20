# Lion-Cage Verification（笼中狮式验证 / Spec-vs-Intent Gap）

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆☆/5 | 给出一个可复用的**验收层次划分**：语法层「已证明正确」≠ 语义意图正确；用「数学家用笼子抓狮子」类比精确刻画了形式验证的可传递边界，并命名了 `specification-derived compiler development` 这一实践 |
| 采用广度 | ☆☆/5 | 单一作者 + 单一靶标（Anthropic Rattle / AnTT），但同类手法已被其用于 Dart 解析器、drift 的 SQLite 解析器，具备**跨项目可复用方法论** |
| 时间新鲜 | ☆☆☆☆☆/5 | Rattle 发布次日即发现并公开（2026-12-18 发布 → 12-19 博文），HN 当日 561 points |
| 社区热度 | ☆☆☆☆/5 | HN **561 points**；GitHub 用户 gavinray 实际编译复现全部 3 个 bug 并贴出报错；r/rust、Lobsters、X 多渠道讨论 |
| **总体判断** | ✅ | **新范式** |

## 技术定义 (What)

Rattle 是一个 Rust-like 新语言（Anthropic 研究预览），其解析器被**形式证明**与规格一致。但三处 bug 全部不在证明里，而在**规格本身**：规格精确地描述了作者不打算要的行为（`#[allow]` hint 后的 char literal 导致 match 被拒、名为 `spec` 的 supertrait 令 trait 声明失败、bounds 之后的 target clause `for "x86-64-v3"` 被误读为 higher-ranked bound）。

## 行业痛点 (Why)

「机器已证明」正在成为可信度的终点符号。但证明的传递链是**三段**：证明 ↔ 规格 ↔ 作者意图。形式化方法只闭合第一段；把「已验证」当作「无 bug」的充分条件，会在最不该失守的环节失守。

## 旧范式 vs 新范式

- **旧做法**：verified ⇒ 正确（把验证器当 oracle）；测试只覆盖被想到的路径。
- **新做法**：承认**规格也是被编写出来的、也会写错**；用「控制组（control）」方法取证 —— 找一段只差几个 token 却被接受的最小程序，反证拒绝是规格偶然所致，而非设计决策。这正是 3 个 bug 的构造方式。

## 生产力影响 (How)

- 给形式化团队一条**可执行的评审清单**：审查规格与意图的一致性，而不是只审查证明。
- 提出可立即落地的修法（例如：bounds 后的 `for` 只需检查是否跟 `<` 即可区分两种语义）。
- 对语言设计者：**属性/hint 的 token 前瞻、契约关键字与普通标识符重叠** 是结构性雷区。

## 采用成本

- 读者：10 分钟阅读 + 一段最小复现代码即可理解。
- 团队落地：需要「规格审计」角色与双人构造控制组的纪律，本质是流程成本而非工具成本。

## 采用案例

- 靶标：https://github.com/anthropics/rattle + AnTT 证明助手（研究预览，2026-12-18）。
- 第三方复现：HN 用户 gavinray 编译 Rattle 并贴出三条 error（`expected a pattern` / `expected '{'` / `expected another token`）。
- 方法迁移先例：作者此前在 Dart SDK 解析器、drift 的 SQLite 解析器中用过同一手法。

## 风险/局限

- **归类争议**：作者自承「你可以两边说」—— 按定义解析器是正确的，被拒程序形式上不算 Rattle。
- 影响面偏固化：仅研究预览语言、仅语法层；不等于语义/类型系统也有同等 bug。
- 方法论依赖「作者是否愿意承认 intent 与 spec 不一致」，缺乏自动化。

## 核心线索

- 博文：https://modulovalue.com/blog/bugs-in-a-verified-parser/
- 首发来源：HN（561 points，2026-12-19）
- 发布时间：2026-12-19
- 当前状态：**活跃 / 研究预览期**
