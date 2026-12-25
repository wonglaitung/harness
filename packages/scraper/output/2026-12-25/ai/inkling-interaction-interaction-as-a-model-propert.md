# Inkling Interaction — 交互性属于模型本身，不是外部脚手架

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆☆/5 | 「**interactivity should be part of the model itself rather than external scaffolding**」——把交互性作为预训练目标；提出**时间对齐微回合（time-aligned micro-turns）**、**并行输出流（parallel output：fork 出 agentic 支流再 merge 回主流）**、以及把预训练 loss 拆成「说什么（what）」与「何时说（when）」两个独立 scaling law 项 |
| 采用广度 | ☆☆☆/5 | Brilliant（实时数学家教 Koji）、Abridge（临床助理，知道何时闭嘴）已上线；开放 Interaction API 候补名单 |
| 时间新鲜 | ☆☆☆☆/5 | 2026-05 研究预览 → 2026-12-22 正式开放（范式首提 7 个月，正式产品 <1 月） |
| 社区热度 | ☆☆☆/5 | HN 216 points |
| **总体判断** | ✅ | **新范式** |

## 技术定义 (What)

约 410B 总参 / 11.6B 激活的互动模型：
- 全双工：同时在听、看视频、说、调工具
- **自定节奏**：context 决定何时插话、何时沉默（Abridge 案例：只在被点名时说话）
- **并行输出**：主流保持在场，同时 fork 支流做 agentic 任务并把结果合回主流
- 微回合级动作空间统一（listen / speak / watch / call tool / 收结果）
- 音频 token 率从 20Hz 砍到 10Hz；全双工数据从 100B 扩到 400B token

## 行业痛点 (Why)

SOTA 的「实时语音 Agent」= 一个模型 + 三层外部脚手架（VAD 断路器、回合抢占逻辑、并行任务编排）。脚手架决定了「何时开口」，模型只决定「说什么」——于是延迟、抢话、沉默都不可训练、不可优化。

## 旧范式 vs 新范式

- **旧做法**：实时 Agent = STT → 脚手架（VAD/turn-taking/routing）→ LLM → TTS；交互时机由工程规则控制，无法端到端学习
- **新做法**：交互时机是模型输出的一部分。scaling law 分别拟合「what」和「when」两个 loss 项，直接指导预训练决策；并行任务由模型自己 fork/merge

## 生产力影响 (How)

- 语音 Agent 的核心难点从「VAD 阈值调参」变成「训模型」
- 「何时保持沉默」成为可评估、可训练的能力（Abridge 场景此前无解）
- 主流不中断即可后台完成任务，用户体验从「回合制」变「持续在场」

## 采用成本

高（对自建者）：需自训/微调，且 Interaction API 仍在候补。低（对使用方）：playground 已可直接试。

## 采用案例

- **Brilliant**：学生口述解题，模型实时写数学、给视觉反馈、错误时及时介入
- **Abridge**：诊前简报 → 就诊中全程安静记笔记 → 被点名才发言
- **Playground**：同时产出图表 + 3D 模型 + 网页，且对话不断

## 风险/局限

- 需后端 reasoning model 兜底最难任务，「何时交棒」仍是工程问题
- 交互模型扰动的失败模式（过度主动 / 抢话）缺少公开评测集
- API 未全面开放

## 核心线索

- 来源：https://thinkingmachines.ai/news/inkling-interaction/
- 前置研究：https://thinkingmachines.ai/blog/interaction-models/（2026-05）
- 发布时间：2026-12-22
- 社区证据：HN 216 points
- 当前状态：活跃
