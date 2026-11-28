# CI-Scheduled Benchmark Bucket（基准结果即公开数据桶）

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆/5 | 「基准落成结构化数据桶、仪表盘只是视图」是有价值的做法转向，但本质是 DevOps + 命名规范的组合，未提出新术语 |
| 采用广度 | ☆/5 | 目前由 ggml-org 在 AMD 硬件上落地，尚无其他项目跟进同一模式 |
| 时间新鲜 | ☆☆☆☆/5 | 2026-11-26 上线，工作流为近期新建 |
| 社区热度 | ☆☆/5 | 来自 Hugging Face 官方博客，未见 HN/GitHub 独立讨论量级 |
| **总体判断** | ⚠️ | **观察中 — 做法优于既有实践，但概念增量和社区验证都不足，先作为模板记录** |

## 技术定义 (What)
llama.cpp × AMD 基准仪表盘把本地推理的性能基准从「一次性公布的排行榜」改成「持续生产的数据资产」。两条 GitHub Actions 工作流（gfx1151 / gfx1201）每周定时在 llama-install.sh 的预编译二进制上跑 llama-bench（Flash Attention 开/关 × 10 次重复），结果按 `<build>/<hardware>/<model>/<quant>.jsonl` 写入 Hugging Face 公共 Storage Bucket。

前端仪表盘不是数据主人，只是这个桶的一个视图。指标被刻意拆成两个不相干的参考负载：PP512（处理 512 个输入 token）与 TG128（生成 128 个 token），另设 Context scaling 视图观察吞吐随已有上下文增长如何衰减。

## 行业痛点 (Why)
本地推理性能随模型、kernel、构建版本持续漂移，但历史上这类数据只以「某次评测的截图/表格」存在：不可版本化、不可追平、不可被程序消费。开发者在「升级这个 build 值不值得」的判断上基本靠传闻和零散博客，无法回答「我上次跑的那个 build，吞吐是掉了还是涨了」。

## 旧范式 vs 新范式
- **旧做法**：基准是一次性事件。某人跑一遍，发一篇博客或一张静态排行榜表格，数据与产出它的构建版本脱钩，几个月后无法复现也无法追溯趋势。
- **新做法**：基准是持续集成的一条常设产物。CI 定时跑 → 结果落成结构化公共文件 → 仪表盘只是视图。权威性来自「桶 + 命名规范 + 可重跑的工作流」，而不再是「某个人的一张表」。

## 生产力影响 (How)
把「这个 build 该不该升级」从经验判断变成可查询的事实：Build history 直接给出同一模型同一量化的吞吐曲线，Context scaling 则预先暴露长上下文下的塌陷拐点。对本地推理的部署决策（选卡、选量化、选 build）实质缩短了反馈回路——因为这些数据既可以直接读，也可以被 Agent 直接读。

## 采用成本
复刻成本主要在硬件与 CI 分钟数：需一台目标硬件常驻（AMD 侧由 AMD 提供测试基础设施），加上每周定时工作流和 10 次重复的跑量。工具链无需新增，llama-bench 与 Actions 都是现成的；真正的成本是「愿意把评测写成长期契约」的组织耐心。

## 采用案例
- **ggml-org / llama.cpp**：AMD Ryzen + Radeon 两条硬件线的周度基准，模型集已含 Inkling 2 Mini、Qwen、Gemma、gpt-oss、LFM，覆盖 dense 与 MoE 两种架构，量化从 Q4_K_M 到 BF16。
- **复用方式**：博客明确给出数据源路径，鼓励他人拿同一份 jsonl 自建图表或与本地实测对照。

## 风险/局限
- **单一硬件族**：目前只有 gfx1151 与 gfx1201 两档，结论外推到其他卡没有依据。
- **参考负载偏窄**：PP512/TG128 从 context depth 0 起测，不代表真实长会话；Context scaling 只是补充视图而非主判定。
- **无第三方复核**：数据由厂商提供基础设施、同一批人跑、同一批人展示，缺少独立复现。
- **概念门槛低**：这更像一个好的工程习惯，而非可被引用的新范式——若三个月内没有第二个项目照此发布数据桶，应降级为「最佳实践」。

## 核心线索
- 仪表盘：https://ggml-org-llamacpp-amd-bench.static.hf.space/index.html
- 数据桶：https://huggingface.co/buckets/ggml-org/install.sh-benches-data
- 工作流：https://github.com/ggml-org/llama-install.sh/blob/master/.github/workflows/bench-gfx1151.yml
- 来源：https://huggingface.co/blog/ggml-org/llamacpp-amd-bench
- 发布时间：2026-11-26
- 当前状态：试验中（单组织落地）
