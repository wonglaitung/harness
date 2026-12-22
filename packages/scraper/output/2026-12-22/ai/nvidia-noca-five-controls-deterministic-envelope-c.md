# NVIDIA NOCA + Five Controls — Deterministic-Envelope Computer Use

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆☆/5 | 明确立论「agent 不能自我限制，限制必须来自模型之外」；提出三条安全条件 + 五条工程控制 |
| 采用广度 | ☆☆☆☆/5 | NVIDIA Labs 官方框架 + arXiv 2612.29645 + OpenShell 沙箱分层，可作为研究基线 |
| 时间新鲜 | ☆☆☆☆☆/5 | 2026-12 首发，GitHub 单日 +3,282 stars |
| 社区热度 | ☆☆☆☆☆/5 | GitHub trending 第 1（3,282 stars today）+ arXiv + 官方 blog 三件套 |
| **总体判断** | ✅ | **新范式** |

## 技术定义 (What)

NOCA 是「computer-use agent」的开放研究框架：一条终端脚本并行驱动 8 台 VM / 8 个沙箱 / 8 个任务；架构上把**规划、动作、完成声明**交给模型，把**可达范围、哪些提案生效、何时算完成**交给模型之外的确定性代码。底层沙箱由 NVIDIA OpenShell 提供（文件系统与网络运行时控制）。

## 行业痛点 (Why)

CUA 通过 GUI 而非 API 操作机器，意味着它能像人一样读网页/文档/邮件，也意味着它能**带着用户权限执行注入的恶意指令**。模型对齐与幻觉无法单独解决：失效发生在环境层（页面误导、连接中断、虚报完成），而非仅推理层。

## 旧范式 vs 新范式

- **旧做法**：靠提示词 / 模型自律 / 事后审核；把「安全」当作模型属性
- **新做法**：安全是**外部架构属性** — 模型只能提出提案，确定性代码裁决

## 三条安全条件（可作评估维度）

1. **Bounded authority** — 被误导时损害被困在任务范围内
2. **Intended effects only** — 每个动作按意图执行，不重复、不留盲区
3. **Verifiable outcomes** — 完成必须有可验证证据

## 五条工程控制

1. 只授予任务所需的系统与凭证（credential separation）
2. 动作执行前**校验屏幕未变**（防基于过期观测行动）
3. 防止意外重复动作（幂等 / 去重）
4. **把人类审批绑定到被审阅的那个具体动作**（而非泛化授权）
5. 完成声明必须可追溯到已记录的证据

## 生产力影响 (How)

- 给出可复现的 CUA 安全基线：OSWorld 1.0 88.1%、OSWorld 2.1 44.4%、WebArena-Verified 76.4%、MyPCBench 63.6%、WeaveBench 42.1%
- 不同模型可在**同一套保障**下比较，使「安全约束下的能力」成为可比数字

## 采用成本

中：需搭建多 VM + OpenShell 沙箱；适合安全研究与基准评测，非即插即用产品。

## 风险/局限

- 明确标注为**实验性 toolkit**，面向研究者
- 强外部裁决会降低可完成任务的覆盖面（约束与能力的权衡本身是研究问题）
- 沙箱逃逸与目标机真实副作用仍是未解边界

## 核心线索

- GitHub：https://github.com/NVIDIA/NOCA
- 论文：https://arxiv.org/abs/2612.29645
- 五控制说明：https://research.nvidia.com/ai-security/five-controls-help-keep-computer-use-agents-within-scope
- 发布时间：2026-12
- 当前状态：活跃（单日 3,282 stars）
