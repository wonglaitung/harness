# OpenAI Math Repository — Manuscript-Catalogue-as-Research-Data（论文目录即研究数据集）

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆☆/5 | README 明确把 736 篇论文定义为「raw research data, rather than polished academic papers」；引入「formalization coverage 作为头条指标」「reasoning-trace 作为独立发布层级」「withdrawable manuscript」三个新原语 |
| 采用广度 | ☆☆/5 | 目前为单一机构自建仓库，但已出现第三方净室复算项目（tanclary/riemann-blueprint）、第三方社区补全仓库（kim-em/exotic-s4）；README 自述「正在探索 community-hosted repositories」 |
| 时间新鲜 | ☆☆☆☆☆/5 | 2026-10-06 首次公开（HN 45 分），2026-12-04 仍在更新（新增 4D 光滑 Poincaré 反例）；远小于 6 个月 |
| 社区热度 | ☆☆☆☆/5 | 单条 HN 帖子仅 45 分，但其**衍生讨论**极热：resolution-of-singularities 494 分 / 355 评论、Vitalik 拆解 245 分、4D Poincaré 150 分，合计 1081 分——热度集中在产出物而非仓库本身 |
| **总体判断** | ✅ | **新范式** |

## 技术定义 (What)

OpenAI 把内部模型产出的数学成果按「manuscript family（论文族）」组织成一个持续更新的 Git 仓库：当前 **736 篇文稿 / 376 个族**，覆盖集合论到量子场论，每篇附 BibTeX、源码与构建指令；**约 42% 的主结果带有 Lean 形式化**，形式化清单在 `lean/formalization.yaml` 中逐条登记并给出验证配置；另有 10 个族额外发布**推理摘要（reasoning traces）**。

关键的是发布口径：仓库自称「raw research data」，并对「credit、precedence、concurrent work」**完全让渡给数学社区裁决**；历史版本永久保留，**允许撤回**（2026-10-08 曾一次性撤回 3 篇）。

## 行业痛点 (Why)

大模型开始产出可发表级数学结果后，现有的学术发布制度全部失效：预印本服务器假设「作者是人类且可追责」，同行评审假设「审稿速度与产出速度同量级」，而模型的产出速度是 4000 个问题一批。结果就是——没人知道某条 AI 数学结论是否已被推翻、是否有人先做过、能不能引用。

## 旧范式 vs 新范式

- **旧做法**：arXiv 预印本 = 一篇一篇投递，作者署名，无形式化要求，撤稿罕见且需申诉，读者自行判断可信度。
- **新做法**：一个 Git 仓库 = 批量提交的**数据目录**，显式声明每条结果的验证层级（有 Lean / 无 Lean），把「验证覆盖率」当作品发布的首类指标，把「推理过程」作为可选披露层，把优先权判定外包给社区，撤回用 commit history 表达。

## 生产力影响 (How)

对研究者：从「读论文猜真假」变成「按 formalization.yaml 过滤」——只有 42% 能直接采信，其余按 README 自述「could have issues」处理。这实际上建立了一条**可操作的可信度分级线**。对工程团队：仓库结构（manuscript family / citation / build / lean catalogue / Comparator 校验）是一套可直接复用的「AI 产出物发布模板」。

## 采用成本

克隆即用，无门槛。但要真正复用形式化结果需 Lean 4 + Mathlib 工具链；要复算需下载 lean4export 内核导出（单例已达 61.5 GB）。判断「哪些结果可依赖」的成本最高——必须逐条读 formalization 状态。

## 采用案例

- **kim-em / exotic-s4**：数学家 Kim Morrison 依据该仓库的 4D Poincaré 反例建立蓝图仓库，公开邀请「把你的 AI 指向这个仓库」来补全缺失的 Lean 证明。
- **tanclary/riemann-blueprint**：第三方把仓库中一份 17.37M 行 Lean 证明当作编译器 IR 做可达性分析（详见另一份 One-Pager）。
- **HN 讨论**：resolution of singularities 帖子 494 分、355 评论——社区把这份目录当作真实数学事件在争辩。

## 风险/局限

- **42% 是自报数字**，且「formalized」不等于「correct」；未形式化的 58% 无任何强制校验。
- **撤回机制缺乏审计记录**：3 篇撤回的具体原因未在仓库首页说明，外部无法判断是技术错误还是优先权冲突。
- **credit 让渡给社区**在实践中等于没有仲裁者，可能引发长期归属争议。
- 模型为未发布内部模型，结果不可独立复现——这是与「开放科学」的根本张力。

## 核心线索

- 仓库：https://github.com/openai/math
- 目录：https://github.com/openai/math/blob/main/CONTENTS.md
- 首发来源：HN「Mathematical manuscripts and supporting proof artifacts produced by OpenAI」 https://news.ycombinator.com/item?id=49984976
- 发布时间：2026-10-06（首发）／2026-12-04（最新增量）
- 当前状态：活跃（持续增量更新）
