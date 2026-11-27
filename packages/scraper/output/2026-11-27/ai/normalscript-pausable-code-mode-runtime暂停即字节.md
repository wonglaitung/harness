# NormalScript (psychoscript) — Pausable Code-Mode Runtime（暂停即字节：把 Agent 脚本的中断点做成可序列化的运行态）

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | 提出「paused run = bytes」：把运行态序列化当作 code-mode 的一等原语，而非靠 DAG 或常驻 isolate 实现可恢复性。命名明确（code mode / program.suspend / toBytes） |
| 采用广度 | ☆☆/5 | 尚处出现期；站内宣称 400+ 组织使用，但缺乏第三方项目引用证据 |
| 时间新鲜 | ☆☆☆☆/5 | 2026-11 首次进入 HN 视野（HN 105 points），属 <6 个月新项目 |
| 社区热度 | ☆☆☆/5 | HN 105 points；GitHub 未进 trending 头部，讨论集中在「Agent 脚本如何中断恢复」 |
| **总体判断** | ✅ | **偏新范式（概念创新 + 时间新鲜 + 中等社区共鸣，3 项中 2 项强满足）** |

## 技术定义 (What)
一个可嵌入 Node ≥24 / Bun ≥1.4 的纯 JavaScript 包（MIT），脚本编译成字节码后在进程内紧凑 VM 上跑，无需 WASM、原生插件或 worker。它专为 Agent 的 "code mode"（Agent 写一段脚本串联多次 host 调用，而非逐次工具调用）设计。核心原语：`program.suspend()` → `toBytes()` → `runtime.resume(fromBytes())`，把等待中的运行暂停并序列化成字节，在任意进程、同一 build 与同一 globals 下继续执行并得到同一结果。`Host.namespace` 支持大型工具目录惰性解析，`Host.durableFn` 让长任务跨越 suspend 存活。

## 行业痛点 (Why)
Agent 采用 code mode 后，一段脚本可能中途要等长任务（几分钟到几小时），但运行态在内存里——进程重启、一次部署、一次超时，整段脚本连同已完成的 host 调用全部作废。传统解法是让 Agent 写「可恢复步骤机」或改用工作流引擎，等于把表达力从代码退回 DAG；另一条路是把整个 VM 塞进 WASM/isolate，运维成本高。缺的正是「暂停一个普通脚本并把它变成字节」这个中间形态。

## 旧范式 vs 新范式
- **旧做法**：把 Agent 编排限制成工作流 DAG（循环与 `Promise.all` 写不出来）；或把脚本跑在常驻内存的 VM/isolate 里（重启即失忆）；或在脚本层手写 checkpoint/幂等（负担推回模型，模型经常写错）。
- **新做法**：脚本照常写成顺序代码（async/await、generator、class、顶层 await），运行到等待点由 `program.suspend()` 主动暂停，整个运行态 `toBytes()` 成字节串——字节串即持久化单位、即跨进程交接单位。恢复时 `fromBytes()` + `resume()` 在另一台机器继续跑，语义不变。配合 `Host.fn` 的 `idempotent` 标记，重放不重复副作用。

## 生产力影响 (How)
- 对做 Agent 平台的团队：code mode 从「玩具式优化」变成可上线选项——长任务不再要求进程常驻，可按需在无状态 worker 上恢复，天然适配 serverless/容器化。
- 编排表达力保留完整 JavaScript（循环、分支、并发），不用退回 DAG。
- 对 Agent 自身：一段脚本可跨多次工具往返，token 与调用次数显著下降，并额外获得崩溃恢复能力。
- 附带能力：`limits: { timeoutMs }` + AbortSignal 提供内建执行沙箱边界；错误返回 kind/message/suggestions，便于模型自修复。

## 采用成本
- 低到中：`npm` 安装即用（MIT、无 WASM/原生依赖），API 面积极小（`Runtime.make` / `Host.fn` / `program.run` / `suspend` / `toBytes` / `fromBytes`）。
- 真实成本一：必须接受它是「JavaScript 严格模式子集」——test262 通过 19,408 项、跳过 2,845 项已知缺口，说明存在明确语义边界，需评估自身脚本是否落在缺口里。
- 真实成本二：resume 可复现性要求同一 build 与同一 globals，版本升级期间的在途运行需自建兼容/排空策略。
- 真实成本三：host 函数参数与返回值均按拷贝传递，大对象传输需自行设计引用/分片。

## 采用案例
- **Agent code mode 编排**：Agent 写一段脚本 `invoices.list().filter(...)` 后并发 `remind()`，一次执行完成多次工具调用，避免多轮往返。
- **长任务脚本续跑**：脚本内 `await fetchMetric(n)` 等待外部长任务，`suspend()` 落字节，任务完成后在另一进程 `resume()` 拿到 `60`。
- （第三方采用案例公开证据不足，此处不虚构。）

## 风险/局限
- **子集语义风险**：2,845 个跳过的 test262 用例是硬边界；若 Agent 生成的代码用到缺口特性，失败模式可能是「静默不支持」而非报错。
- **可复现性耦合**：resume 依赖同一 build 与 globals，滚动发布期间是运维难点，文档未给出跨版策略。
- **生态早期**：GitHub 未进 trending 头部，第三方集成与生产案例证据薄弱；「400+ 组织」为站内自述。
- **与既有方案重叠**：Hatchet / Temporal 类持久化执行引擎已覆盖「可重试任务」；本项目的差异点是保住「一段普通脚本」的表达力，而非持久化本身——若团队已深度使用工作流引擎，收益需实测。

## 核心线索
- 官网：https://psychoscript.com/
- GitHub：https://github.com/anomalyco/psychoscript
- 首发来源：Hacker News「NormalScript: A perfectly normal scripting language」105 points
- 发布时间：2026-11
- 当前状态：活跃（早期，v0 阶段文档完整但缺跨版兼容说明）
