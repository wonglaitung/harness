# OpenAI Voyager + GPT-Ada — Spec-to-Silicon / Cost-Equivalent-Throughput（规格到硅片 / 成本当量吞吐）

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆☆/5 | 首次把「书面规格 → 乱序 64-bit RISC-V 核心 RTL」立为可验证任务：微架构交给模型选，EDA + Spike 仿真作裁判，90% 设计同时满足三条标准；CPU 吞吐 5.0× 参考核心（GPT-6.3 Astra 2.1×、GPT-6.2 Astra 1.6×） |
| 采用广度 | ☆☆☆/5 | Voyager 计划向 select companies / research orgs 发放「下一代能力跳跃」访问权；GDPx（SemiAnalysis）与 AgentX 1.0 第三方基准被用作验收口径 |
| 时间新鲜 | ☆☆☆☆☆/5 | 2026-12-25 前后发布 → 约 1–2 天 |
| 社区热度 | ☆☆☆☆/5 | OpenAI 官方博客 + SemiAnalysis 独立验证（benchmarks validated by SemiAnalysis）；HN 同期多条 OpenAI 能力条目 |
| **总体判断** | ✅ | **新范式（AI 从「写代码」升级为「设计硬件与成本结构」）** |

## 技术定义 (What)
- **GPT-Ada**：在极长推理预算（Persistent mode）下，把自然语言规格编译成可仿真、可流片的 RTL 代码，并在 EDA 回路里自我迭代的模型。
- **Voyager**：把最强模型（GPT-Ada 为第一个）以「能力跃迁前访问权」方式开放给少数公司与研究机构的项目，用于解长期难题。
- **两把尺同时被使用**：GDPx 芯片设计分（37.1 vs Claude Fable 5.2 的 15.6）+ AgentX 1.0（对比公开最优实现）+ **per-dollar 性价比**（不是 per-token）。

## 行业痛点 (Why)
1. 芯片设计与 GPU kernel 调优是人类瓶颈：一名顶级工程师的产出量与迭代周期决定整个推理成本曲线。
2. 已有 AI 编程评测只测「是否写对代码」，不测「在面积/功耗/带宽硬约束下是否胜过人类最优实现」。
3. 成本改善从未被当作模型能力的一等证据 —— 「同一条流量，$100M 硬件账单」是否可被改写，此前无人量化。

## 旧范式 vs 新范式
- **旧做法**：模型当 copilot 补全 RTL / kernel；性能提升靠人反复 profile；模型能力用 benchmark 分数（MMLU/SWE-bench）表达。
- **新做法**：模型接一份书面规格，自主选微架构、写 RTL、串起 EDA/Spike 验证回路，把「胜过参考实现 + 面积/功耗约束」当作通过条件；性能改进直接换算成 **per-dollar 吞吐**（$100M → $28M）与 **generation speed（>300 tok/s/user）**。

## 生产力影响 (How)
- **硬件设计**：RTL 设计的单位成本与周期大幅下降，小型团队可探索多个微架构分支。
- **推理经济学**：同一预算下可买到数倍有效吞吐；AMD MI355X 上模型写的 kernel 在 per-dollar 上超过公开最优 GB300 NVL72 实现。
- **跨域外溢**：同一套「规格→可仿真工件→机器裁判」流程被复制到 3D 场景/游戏（Blender + 物理仿真 480Hz 轮胎采样、12 条全代码生成音轨）、机器人（性能与通用性取舍松绑）。

## 采用成本
- Voyager 为申请制早期访问，无公开定价；需要现成的自动化验收设施（仿真器、基准、留出工作负载）才能复现这类结果。
- 复现门槛不在模型而在**评价基础设施**：没有 Spike 式参照仿真器与留出工作负载，产出无法被判定为「通过」。

## 采用案例
- **CPU 设计**：给定 RV64GC 规格，GPT-Ada 产出通过 Linux boot 与内存测试的乱序核心，平均估算吞吐 5.0× 参考核心。
- **Kernel 优化**：AgentX 1.0 上以「保留模型质量的加速」为唯一目标，结果使 GPT-6.3 Astra 在 Codex 中吞吐 +30%（延迟相当）。
- **动画/游戏**：GPT-Ada 生成可编辑 3D 世界，CRITTERZ Island 由模型生成角色、动画、环境与游戏机制，直接转为可玩 Unreal 游戏。
- **GDPx**：37.1（persistent mode），为 Claude Fable 5.2（15.6）的 2 倍以上，涵盖发现设计缺陷、功耗/面积受限的性能提升、物理版图优化。

## 风险/局限
- 多数结果为仿真估算（instruction-level 吞吐 = IPC × 估算最高频率），**尚无自研流片实测**。
- 结果由 SemiAnalysis/OpenAI 联合口径发布，独立复现者缺席；「per-dollar 对比不同代平台」需注意代际与测量窗口差异。
- Voyager 是受控早期访问，外界无法独立验证能力边界的普遍性。
- 依赖既有 EDA/仿真器作为裁判，若裁判本身不完备（验证不完备性），高分可能不代表真实流片质量。

## 核心线索
- 主文：https://openai.com/index/voyager （GPT-Ada 能力跃迁 + Voyager 计划）
- 相关： https://openai.com/index/animating-worlds 、 https://openai.com/index/next-generation-game-development/ 、 https://openai.com/index/advancing-chip-design-with-our-models/
- 基准：https://gdpx.semianalysis.com/
- 发布时间：2026-12-25 前后
- 当前状态：活跃（早期访问中）
