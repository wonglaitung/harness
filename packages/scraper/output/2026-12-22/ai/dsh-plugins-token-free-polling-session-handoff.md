# dsh-plugins — Token-Free Polling + Session Handoff（零 token 轮询 / 会话交接）

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | 「**Scheduled scripts：后台轮询但不花 token**」——调度原语与 LLM 回合解耦；同时「**Session handoff：把长会话交接给一个带 brief 的新会话**」，把上下文预算变成显式的可移交物 |
| 采用广度 | ☆/5 | 单一第三方插件包，尚无独立项目集成 |
| 时间新鲜 | ☆☆☆☆/5 | Show HN 85 points，2026-12 首现 |
| 社区热度 | ☆☆/5 | Show HN 85 points（早期） |
| **总体判断** | ⚠️→✅ | **新范式候选（概念清晰·采用面待扩散）** |

## 技术定义 (What)

面向 **DeepSeek Harness** 的插件包，把一个「多 Agent 并行」的编码工作台拼齐：

- **Kanban board**：侧栏只列正在跑的会话和**等你决策的**会话（不是全部会话）；
- **Session workspace**：单会话居中，文件/评审/相关会话叠在上方或旁边；
- **Session handoff**：把长会话交给一个**新会话 + 一份 brief** 继续；
- **Sidecar card**：一眼看到每个会话的目标、当前请求、问题；
- **YAML workflows**：从 YAML 文件重跑多步例行流程；
- **Scheduled scripts**：**后台轮询某件事，不消耗 token**；
- **Git review**：在会话内评审提交，并把代码行**引用回给 Agent**。

## 行业痛点 (Why)

1. **长会话必然撞上下文墙**——要么 compact 丢信息，要么新开一个从零讲起。Handoff 把「上下文管理」变成一次显式交接。
2. **Agent 并发后人类成为瓶颈**——几十个并行会话里，人不知道哪个在等自己。Kanban 侧栏用「运行中 / 等你」二分类替代时间排序。
3. **轮询是最贵的 token 浪费**——"CI 好了吗？"这类问题每问一次就是一次 LLM 回合。Scheduled scripts 把它降级为**确定性脚本**。
4. **评审输出无法回到 Agent**——Git review 的「引行回传」把人类评审变成新的 Agent 输入。

## 旧范式 vs 新范式

- **旧做法**：上下文靠 compact；并行会话靠标签页堆叠；轮询靠让 Agent 反复醒来问；评审结果靠复制粘贴。
- **新做法**：**交接（handoff + brief）是一等动作**；**会话列表按"是否阻塞人类"排序**；**轮询下沉为不耗 token 的脚本**；**评审行号成为结构化回传通道**。

## 生产力影响 (How)

- 长任务从「一鼓作气做完」变成「可分段、可交接」（人能睡，Agent 接力）；
- 把 LLM 的昂贵注意力留给**需要判断**的步骤，把**观察**交给确定性脚本；
- 多 Agent 并行时，人的注意力按「阻塞点」而非「时间」分配。

## 采用成本

低：MIT 协议插件包，`npx`/插件安装；要求使用 DeepSeek Harness。

## 采用案例

- **Show HN 提交本身**（85 pts）：作者把自己的日常工作流拆成 8 个插件公开。
- **可复用子概念**：`Scheduled scripts`（零 token 轮询）可独立移植到任何 harness。

## 风险/局限

- 绑定 DeepSeek Harness；跨 harness 不可携（与 Harness-Portable 竞争趋势相悖）。
- Handoff 的 brief 质量决定接力成败——brief 写漏的东西在新会话里**永久丢失**。
- 早期项目，活跃度与维护者带宽未知。

## 核心线索

- 站点：https://lukstei.com/dsh-plugins/
- GitHub：https://github.com/lukstei/dsh-plugins
- Show HN：https://lukstei.com/dsh-plugins/ (85 points, 2026-12)
- 当前状态：**活跃 / 早期试验**（MIT）
