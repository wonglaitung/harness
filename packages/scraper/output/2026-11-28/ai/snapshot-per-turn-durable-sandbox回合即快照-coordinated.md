# Snapshot-per-Turn Durable Sandbox（回合即快照 / Coordinated Snapshot）

## 技术定义 (What)
把 Agent 沙箱的「一次工具调用」同时定义为一个（1）不可变对象存储快照、（2）可重试的持久化任务、（3）可 fork 的分支点。Hatchet 的博客把这个范式命名为「coordinated snapshot」——即把 Agent 状态明确拆成三部分（filesystem 工作区、context 喂给 LLM 的 token 序列、session 工具调用历史）并在一个回合结束时把三者原子地快照下来，存进任意 S3/GCS/Azure 对象存储。Brickie 是它的开源实现：基于 Kubernetes SIG 的 agent-sandbox 控制器 + 自研快照/恢复，每次改变工作区的调用都产出一个不可变快照；重试时先找到该快照，绝不重复执行已成功的命令；任何快照都能 fork 出新的沙箱或恢复旧会话。关键是它跑在你自己的 k8s / AWS 账号里，而不是租用厂商端点。

## 行业痛点 (Why)
云上 Agent 的状态是碎的：文件在容器里、上下文在内存里、会话历史在数据库里，三者不同步。所以（a）容器一挂，跑了 40 步的 Agent 只能从头再来；（b）重试一个超时的工具调用，可能把已经生效的写操作再执行一遍；（c）想「试一下另一条路」只能复制整个环境，冷启动几十秒；（d）把沙箱托管给第三方，等于把客户代码交出去。Hatchet 在博客里点名了这个赛道的拥挤程度——一次列出 40+ 家 sandbox 厂商（E2B、Daytona、Modal、Cloudflare、Vercel……），说明「租一个临时容器」这个原语已经是红海且不够用。

## 旧范式 vs 新范式
- **旧做法**：沙箱 = 临时租用的容器 + 每沙箱一块 PVC。持久化靠 PVC，所以每次恢复都要冷启动；唯一的时间点快照是 GKE 私有能力；重试策略由调用方自己写幂等逻辑；想 fork 只能整机复制。
- **新做法**：回合 = 持久化任务 + 不可变快照。每 turn 结束自动落一个快照到对象存储（key = sandbox ID + run ID），该快照同时是重试的检查点（replay-from-snapshot，不重复执行）与分支的起点（fork 新沙箱 / 从任意历史点恢复）。状态持久化从「PVC」降级为「对象存储里的不可变对象」，于是状态与算力解耦：算力可以当牲口杀，状态是牛。

## 生产力影响 (How)
对做 Agent 产品的团队：长时序任务第一次有了「事务边界」——失败不必重跑整条轨迹，成本按失败的那一步计而不是按整条链计。调试体验质变：任意历史回合可以 fork 出来单独重跑，不用复现环境。BYO-cloud 则解决合规问题——沙箱跑在自己的 AWS 账号/k8s 集群，代码不落到第三方。对做基准测试的团队，这意味着同一条轨迹可以用不同代码重放做 A/B，而不必担心环境漂移。

## 采用成本
Brickie 目前 beta（flag/Chart 值/线协议在 1.0 前可变）。需要 Go + Kubernetes 基础，推荐 Kata/gVisor/Nitro 做隔离层，需要接入 Hatchet（持久化执行引擎）当任务底座。本地开发可用 Docker driver，无需 k8s。SDK 走 npm（@hatchet-dev/sandbox），TypeScript 优先。总体：一个已懂 k8s 的平台工程师半天可跑通 local 模式，生产落地需要评估对象存储成本与快照频率（每次写操作一个快照，空间换可靠性）。

## 核心线索
- GitHub：https://github.com/hatchet-dev/brickie
- 来源：https://github.com/hatchet-dev/brickie
- 发布时间：2026-11-28
