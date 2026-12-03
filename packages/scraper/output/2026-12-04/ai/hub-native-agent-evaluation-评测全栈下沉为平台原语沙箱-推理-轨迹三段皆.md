# Hub-Native Agent Evaluation — 把评测全栈下沉为平台原语

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | 把「评测」重新定义为一种平台工作负载：任务=gated dataset、模型=Inference Providers、执行=Jobs 沙箱、结果=私有 dataset 的 session trace。四段拼成一个闭环，并引入 regrade job（只重跑 grader 不重跑 run） |
| 采用广度 | ☆☆☆/5 | 已有 6 个开放模型（Tencent Hy4、Inkling-2-Mini/Small、GLM-5.3/5.3-Flash 等）在 PLE 上完成评测并出榜；Hub 侧提供 natively supported benchmark 与 Harness Leaderboard 两个公共入口 |
| 时间新鲜 | ☆☆☆☆☆/5 | 2026-11-28 发布，属最新一轮 |
| 社区热度 | ⚠️/5 | 官方博客 + 排行榜，热度尚在积累；但由 HF + Harbor 双官方推动，非个人项目 |
| **总体判断** | ✅ | **新范式（评测基础设施层）** |

## 技术定义 (What)
Agent 评测的四个组成部分——**任务容器、模型推理、执行沙箱、结果轨迹**——全部下沉为 Hugging Face Hub 的平台原语：任务作为 gated dataset（含 Harbor task folder 与 Docker 镜像，镜像存于 Hub 容器注册表），模型走 Inference Providers，每个 trial 跑在 HF Jobs 无服务器沙箱（按任务尺寸分配 CPU/GPU），每个完成的 trial 以 **session trace** 格式推送到私有 dataset。启动只需一个 `launch_job.sh`，之后可以关掉笔记本，账单记在组织账户上。

## 行业痛点 (Why)
Agent 评测早已不是「一个 prompt 一个答案」：每个任务是装着完整项目、可能跑着多个 app 的容器，harness 要驱动模型做几十到上百次工具调用，评分可能还需要独立容器加 LLM judge。旧做法要一台装了 Docker 的工作站、一把各家 API key、以及一台必须醒一整天的笔记本；结果散落在本地 `jobs/` 文件夹，无法浏览、无法复现、无法归档。

## 旧范式 vs 新范式
- **旧做法**：本地 Docker + 逐家 API key + 本地 `jobs/` 目录。可复现性依赖研究者自己的机器状态；gated benchmark 的任务内容还容易随 trace 一起泄露。
- **新做法**：评测即平台工作负载。HF Jobs 沙箱按任务尺寸计费、Inference Providers 统一模型入口、session trace 作为一等公民推入私有 dataset 并实时可浏览。gated benchmark 下仍可开放**方法、代码和分数**，而含任务内容的 trace / 镜像留在签署条款的评估组织内部。附带工程能力：**regrade job** 只从 dataset 取回 run archive 重跑评分失败的 grader，不必重跑整个 run。

## 生产力影响 (How)
单次完整 run 成本约 **$7–220**；PLE 29 个任务 × 3 trials，GLM-5.3-Flash 单 harness 约 **$47–60**（几乎全是推理），沙箱约 $2。也就是说「跑一次严肃的 agent 评测」从「占用一台工作站一天」变成「一笔可控云支出 + 一条命令」。

更有价值的副产品是 **harness 变量的显性化**：同一任务、同一模型、同一 judge 下，GLM-5.3-Flash 用 terminus-2 得 **0.273**、用 Codex 得 **0.152**；两个 Inkling 模型则相反，在 Codex 上更好。harness 与模型同等重要——而这一点只有在评测基础设施统一后，才容易被系统性测出来。

## 采用成本
需要三个「薄适配器」：
1. Harbor 环境跑在 HF Jobs **Sandbox API** 上（PLE 还要求按阶段切换网络规则的沙箱 + 多阶段 Dockerfile 镜像）。
2. Codex 类 harness 需在 agent 沙箱内架一个 **relay** 才能抵达模型。
3. grader 必须**只能**访问 LLM judge，不能碰 agent 环境。

加上组织计费配置（`HF_BILL_TO`）与私有 dataset 权限设计，约数天工程量。

## 采用案例
- **google/physical-engineerings-last-exam (PLE)**：29 个长时序工程任务，gated dataset，六个开放模型在 Hub 上出榜，Tencent Hy4 以 34.9 居首。
- **Codex / terminus-2 双 harness 对照**：同一批模型跑两套 harness，直接产出「harness 敏感性」证据，并被汇入公共 Harness Leaderboard。

## 风险/局限
- **harness 不等价**：文中明确 terminus-2 无图像输入且被限制 150 轮，Codex 可看图且无轮次上限——两者分数不能直接横比，容易误读为模型差异。
- **gated benchmark 的私有化代价**：trace 不能公开，第三方无法独立复核过程，只能复核方法与分数。
- **成本随模型变长会话非线性上升**，大模型 + 长 Codex 会话会迅速吃掉预算。
- Hub 沙箱是通用执行环境，极端定制任务（特殊内核、GPU 拓扑）仍可能落回自建。

## 核心线索
- 博客：https://huggingface.co/blog/agent-evals-on-the-hub
- 代码：https://github.com/NielsRogge/harbor-hf-jobs
- 框架：https://www.harborframework.com/
- 榜单：https://huggingface.co/spaces/joelniklaus/harness-leaderboard
- 发布时间：2026-11-28
- 当前状态：活跃（官方推动，配套指南见 agentic-evals 一文）
