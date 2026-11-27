# Deterministic-Bookends Agent Runtime（确定性首尾 + Agentic 中段：编码 Agent 降级为一次 API 调用）

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | "Remote Agents Platform" 明确定义了一种新单元：**编码 Agent 作为远程 API 调用**，而非桌面交互工具。其内部结构创新是「确定性首尾包夹 Agentic 中段」——clone/建分支/发布 MR 用确定性代码保证可预测，只有中间一段交给模型。这一分层此前未被系统命名 |
| 采用广度 | ☆☆/5 | 目前是 iFood 单组织内部的平台化实践（15000+ 仓库全覆盖），尚无跨组织公开采用证据 |
| 时间新鲜 | ☆☆☆☆/5 | 2026-11 发布，属首次公开 |
| 社区热度 | ☆☆/5 | OpenAI 官方客户案例，无 HN/GitHub 讨论数据；但作为"agentic runtime 规模化"的参考架构具有扩散潜力 |
| **总体判断** | ✅ | **新范式（观察中偏强）** — 概念创新成立，且提供了罕见的"万级仓库量产"实证 |

## 技术定义 (What)
把「编码 Agent」从开发者桌面的交互工具，重构为一个远程运行时服务：入口是一个 REST API（提交 prompt + 环境需求），平台在隔离沙箱内的专用 runner 上执行，结果以 Merge Request 的形式回传。关键设计在于 runner 内部把工作流切成三段——开头和结尾是确定性步骤（clone 仓库、导入 skills、建工作分支 / 发布 MR、产出 artifact），中间才是 Agentic 执行（GPT-5.6 Luna）。出口用 Structured Outputs 强制结果符合预定义契约，使「Agent 是否完成任务」变成可编程判断而非人工目测。

## 行业痛点 (Why)
规模化的真正瓶颈不是任务难度，而是执行基础设施。iFood 维护 15000+ 个仓库，每个都需要定期做同样的例行工作（合规校验、修漏洞依赖、跑分析）。单个仓库很好解决，乘上 15000 就崩溃——此前各团队各自造轮子，全都撞在同一堵墙上：缺少一个统一的 agentic runtime。同时，委派执行后产生新问题：如何自动判定 Agent 是否真的做完了？

原文的判断很直接："What was missing wasn't intelligence or a use case. It was execution infrastructure. A dedicated runtime."

## 旧范式 vs 新范式
- **旧做法**：开发者在 IDE 里与编码 Agent 结对，一次处理一个仓库；例行任务（依赖升级、漏洞修复）与需要判断力的工作争夺同一份人类注意力；任务是否完成靠人看 diff 判断。
- **新做法**：例行工程任务被抽象成一次异步 API 调用。开发者开会时提交任务，回来取 MR。确定性步骤负责"可预测性"，Agentic 步骤负责"适应性"，二者拼接使整体工作流可预测。单次运行成本（约 4 美分、数万 token）从"账单细节"升格为架构约束——因为要乘上 15000 个仓库和大量用例。

## 生产力影响 (How)
把"能不能用 Agent"转变为"Agent 能不能被调度"：团队不需要理解 agent orchestration，只需要调 API（"The security team didn't need to build its own agentic runtime"）。例行工作不再争夺注意力，判断力留给真正需要判断的问题。实测收益：内部安全平台迁移后，漏洞修复的改动准确率提升了一倍以上（"the accuracy of those changes, those fixes, more than doubled"）。

对平台方而言，成本成为一等设计变量——模型选择同时看智能、效率、执行速度三者平衡，而非只看 benchmark 分数。

## 采用成本
需要构建：隔离沙箱（含多语言工具链 Python/Java/Kotlin/C#/TS/Rust/JS/Go）、skills 导入机制、分支与 MR 自动化、Structured Outputs 契约定义、任务生命周期管理与实时进度监控，以及到 Nexus/GitLab/Docker/Snyk/K8s/AWS 的出口权限设计。不是小工程，但一次建成可覆盖全组织。

## 采用案例
- **iFood 内部安全平台**：扫描 15000 个仓库的漏洞依赖并尝试修复 → 修复准确率提升一倍以上，安全团队无需自建 agent 基础设施。
- **通用用例**：代码合规校验、性能分析、例行重构 — 均可作为异步 API 任务在会议期间发起。

## 风险/局限
- **契约依赖**：Structured Outputs 只能保证"响应符合结构"，不能保证"语义正确"。若契约设计粗糙，会把失败包装成成功（"whether positive or negative"——始终能拿到响应，但响应未必是真相）。
- **确定性边界的划分是难点**：哪些步骤必须确定性、哪些可以 Agentic，直接决定可预测性。切错边界会让整个运行变成不可审计的黑箱。
- **单点组织的成功可能不可移植**：15000 仓库的规模红利需要足够大的仓库基数才成立；小团队自建 runtime 的投入产出比可能为负。
- **沙箱逃逸与出口权限**：Agent 可访问 Nexus/GitLab/Docker/Snyk/K8s/AWS，攻击面随自由度放大。

## 核心线索
- 来源：https://openai.com/business/customer-stories/ifood
- 发布时间：2026-11（OpenAI 客户案例）
- 当前状态：生产运行（iFood 内部，15000+ 仓库全覆盖）
- 关键人物：Victor Coelho, Senior Software Engineer, iFood
