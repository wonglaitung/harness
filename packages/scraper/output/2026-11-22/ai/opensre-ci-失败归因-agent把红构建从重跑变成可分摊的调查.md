# OpenSRE

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆/5 | 把「CI 失败归因」划成独立 Agent 作用域，并强制区分 CI-caused / code-caused；同时把 CI 不可靠的成本做成度量 |
| 采用广度 | ☆☆/5 | 自托管 + 自有模型，Trendshift 收录，集成 EKS/EC2/CloudWatch/K8s/Git；尚属 public alpha |
| 时间新鲜 | ☆☆☆☆/5 | 2026-11 GitHub trending（Python 日榜 450 stars/day） |
| 社区热度 | ☆☆☆/5 | trending 450 stars/day，Discord 活跃 |
| **总体判断** | ⚠️ | **观察中（方向对，但更像「CI 领域的垂直 Agent」而非范式迁移）** |

## 技术定义 (What)

开源、自托管的 CI/CD 可靠性 Agent（CLI 形态）。当一次 run 失败，它立刻开始调查：读日志、提出假设、验证假设，把「CI 自身导致」的失败与「代码导致」的失败分开，然后推一个待你 review 的修复；同一 Agent 亦可跨栈排查生产事故（联通 EKS / EC2 / CloudWatch / Kubernetes / Git 等）。

它同时输出 CI 成本度量：失败率、损耗的开发者小时、main 保持红色的时长。

## 行业痛点 (Why)

- CI 只说「失败了」，不说「为什么」。交付压力下默认动作是 **re-run**，flaky 检查层层堆积，main 长期红。
- 真正的调查被留给「等哪个资深工程师有空」——故障处理能力被单点瓶颈化。
- Agent 训练最需要「真实任务 + 清晰反馈」，而流水线失败恰好比本地代码任务更慢、更吵、更难复现，于是这块被自动化的收益长期空置。

## 旧范式 vs 新范式

- **旧做法**：red build → 人工翻日志 → 重跑碰运气 → 交给有空的人；CI 成本不可见，flaky 与真 bug 混在同一个「红色」里。
- **新做法**：把「失败归因」定义成 Agent 的独立作用域——日志读取 + 假设检验 + 归因分流 + 待审补丁 + 成本度量，跑在自有基础设施与自有模型上；并用 e2e 云场景测试（tests/e2e）把流水线失败也纳入 SWE-bench 式的可复现评测规范。

## 生产力影响 (How)

- 每位工程师获得同样深度的事故分析，不再排队等资深工程师。
- 「修因不修象」变得可执行：归因分流避免把 CI 抖动当成代码 bug 反复打补丁。
- CI 不可靠第一次变成可度量、可优化的预算项（失败率 / 人时 / main 红时长）。

## 采用成本

一条安装命令（macOS/Linux curl 或 Windows PowerShell）后在仓库内 `opensre` 启动；需要 Git 仓库、自备模型、可选接入云观测栈。当前为 **public alpha**，API 与集成会变。

## 采用案例

- SWE-bench 式自评测：`tests/e2e` 跑云后端场景，`tests/README.md` 用语义化测试目录命名区分 e2e/unit、local/cloud 边界。
- 仓库级 CI 可靠性体检 → PR 上修失败检查 → 常驻模式保持 CI 绿（docs/cicd/overview.mdx 三条路径）。

## 风险/局限

- 同类能力正在被 GitHub Copilot / 各 CI 厂商原生吸收，「垂直 Agent」窗口期有限。
- 归因质量强依赖日志与观测数据质量；日志噪声大时容易退化为「换个说法重跑」。
- public alpha，稳定性与集成成熟度不足；自托管 + 自有模型意味着效果不由厂商兜底。

## 核心线索

- GitHub：https://github.com/Tracer-Cloud/opensre
- 首发来源：GitHub Trending (Python, daily, 450 stars today)
- 发布时间：2026-11
- 当前状态：public alpha / 活跃
