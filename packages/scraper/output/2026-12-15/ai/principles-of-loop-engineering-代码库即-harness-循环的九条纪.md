# Principles of Loop Engineering — 循环工程九原则

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆☆/5 | 首次把「自主 Agent 的循环」立为**可设计的工程对象**，给出 9 条可执行纪律，并首次把 **吞吐量公式** 写成 `T = C / (1 − A)`（C=人工评审容量，A=自动合并比例）——把「多跑几个 Agent」从直觉变成可算的产能曲线 |
| 采用广度 | ☆☆☆/5 | 作者自述在 Pyn 生产环境长期运行（bugfix / patching / monitoring / FIXME docs 多个循环），单日合并 100 → 200 PR；同系列文章（backpressure、missing-parts-of-the-loop、codebase-is-the-harness）形成方法论连载 |
| 时间新鲜 | ☆☆☆☆☆/5 | 2026-12-14 发布 |
| 社区热度 | ☆☆☆☆/5 | HN 289 points |
| **总体判断** | ✅ | **新范式（Loop Engineering 作为独立学科的确立）** |

## 技术定义 (What)

把「让 Agent 自主干活」重定义为**设计循环（loop）而非设计提示**：每个循环 = 一个有单一可度量目的、有背压、有写所有权、有反馈闭环、有自删能力、有停止触发器的持续过程。循环本身不被写进提示词，而是被写进**代码库**。

九条原则（原文编号）：

1. **Backpressure（背压）**：队列满就停发 PR。每个循环有各自的开 PR 上限 L。
2. **Avoid cycles（避免循环互咬）**：每个产物只有一个写所有者，否则两个 Agent 会互相改写（振荡 + 烧 token）。Agent 循环应是 DAG。
3. **Close the loop（闭合回路）**：上线的东西必须能被观测到；作者用 PostHog session recording 让 Agent 自己找问题并修复。
4. **Give loops a purpose（单一可度量目的）**：不要做「mega loop」（找需求+写代码+写文档+度量）。Agent 有**隧道视野**，混合目的会让它给一次小改动写长篇注释。文档应是**独立的循环**，它看不到具体任务，因此对整个支持站点负责。
5. **The codebase is the harness（代码库即 harness）**：harness 放在库里，修复才能复利；代码库只能自我改进如果它能理解自己。
6. **A loop has to be able to subtract（循环必须能减法）**：如果没有任何循环能删代码，这个循环是不完整的。
7. **Slow feedback makes a loop unstable**：反馈越晚，要回滚的东西越多。
8. **The loop cannot rewrite its own instructions**：循环不能改自己的指令——**另一个循环可以**。
9. **Stop triggers and a kill switch**：一个「数字触发暂停」+ 一个人工硬停开关。

## 行业痛点 (Why)

1. **Agent 不是不好用，是没人给它设计「稳态」**。多数团队做的是「请 AI 帮我做这件事」，而不是「设计一个能自我纠错的过程」。
2. **无背压会引发 backlogjam**：自动循环一上午就能把 PR 队列塞满 500 个，冲突与 logjam 反而降到吞吐。
3. **局部最优陷阱**：目标是 meta-stability 而非「此刻绝对正确」——所以需要**明示的回退容忍度**。
4. **反馈延迟**：不接生产的循环形成「开环」，系统能扛很多个开环，但崩塌点是**悬崖不是缓坡**。

## 旧范式 vs 新范式

- **旧做法**：写更好的 prompt → 让 Agent 一次给出正确结果 → 逐个 PR 人工 review → 吞吐上限 = 人力。
- **新做法**：设计过程的**稳定性结构**（背压 / 写所有权 / 闭环反馈 / 单一目的 / 可减法 / 硬停开关）→ 提高**自动合并比例 A**，而不是提高人力 C。文章明确说：从 100 到 200 PR「不是我 review 得更多，而是把 automerge 从 23% 提到 95%，而且我 review 得更少了」。

## 生产力影响 (How)

- 给出可直接落地的架构约束清单：每条循环设 L、每个产物指定唯一写所有者、merge conflict 数作为写所有权代理指标并在超阈值时暂停、另设独立 docs 循环。
- 公式 `T = C/(1−A)` 让团队可以把「Agent 产能」作为工程指标去优化（优化 A），而不是无脑加 C。
- 把「循环不能改自己指令，但另一个循环可以」这类**边界设计**显式化——这是当前 Agent 自我改进讨论里少见的可操作约束。

## 采用成本

- 极低（方法论，无代码依赖）：半天设计循环边界，一周内可跑第一个背压循环。
- 真正的成本是**组织纪律**：必须先写好可度量的反馈源（用量、bug、session recording），否则闭环会退化成开环。

## 采用案例

- **Pyn / per-author**：agent 读 PostHog session recordings 找问题并修复，捕获「用户点击后返回发现数据 stale」与「登录时错误提示没出现」两个真实缺陷，由 review bot 协助修复。
- **文档循环**：runner on schedule，每次取一小批近期改动，看整个特性而非单任务 —— 目的是整站文档，所以不偏袒任何特性。
- **Automerge 流水线**：一个 evaluator 按「需要几双眼睛」给 PR 分级，另一个 Agent 给「PR 描述有多可信」打分。

## 风险/局限

- 强依赖「可测/可观测的目标」；作者明确说看不清目标就无法闭环。
- 编码类循环最难保证写所有权（「多数软件的结构没那么方便」），只能用 merge conflict 阈值做代理。
- 8 条写所有权规则在 DAG 写作上成立，但**代码资产的依赖通常会倒流**，实践需要兜底。
- 作者的 A=95% 是单一实践者的高细节经验，未做横向复现。

## 核心线索

- 原文：https://jonathannen.com/principles-of-loop-engineering/
- 发布时间：2026-12-14
- 社区热度：HN 289 points
- 系列：the-importance-of-backpressure / missing-parts-of-the-loop / codebase-is-the-harness
- 当前状态：活跃（方法论 + 生产实践）
