# CUGA / VAKRA — Harness Engineering Through Configuration（配置即能力杠杆）

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | 明确提出「Agent = 模型 + Harness」，并把 harness 改进固化为**可复用的配置点**（而非 benchmark 专用补丁）。三个具名配置点：execution_mode（codeact / function_calling）、shortlister（llm / embedding / hybrid）、final_answer pipeline（严格格式 + 确定性清洗 + 重试门） |
| 采用广度 | ☆☆/5 | CUGA 为 IBM 开源 harness（Apache 2.0），配套 cuga-apps / cuga-harness-kit；VAKRA-Advanced 已被选为 **SemEval 2027 Task 11**（ACL 2027 同期），test set 2027-01-10 发布 |
| 时间新鲜 | ☆☆☆☆/5 | 配置化结论博客发布于 **2026-12-01**；VAKRA 论文 arXiv 2608.12282（2026-08-12），排行榜 2026-03-24 开放 — 全链路 < 6 个月 |
| 社区热度 | ☆☆/5 | HF 官方博客（IBM Research）；学术侧被 SemEval 2027 收编为主要外部信号，暂无 GitHub star 级社区规模 |
| **总体判断** | ✅ | **新范式（harness 配置化 + 归因量化）** |

## 技术定义 (What)

同一模型权重不变，只改 Agent 的「外壳」（看什么、怎么调工具、怎么给答案）就能拿到大幅性能提升，且这些改动被沉淀成**部署级配置项**而不是一次性 hack。

三个配置点与实测归因：

| 配置点 | 默认 | 新选项 | 贡献占比（估算） |
|--------|------|--------|----------------|
| 执行模式 | `codeact`（先写完整脚本再执行） | `function_calling`（一步一调，看结果再决定） | ~45% |
| 工具短名单 | `llm`（模型自己从全目录挑） | `embedding`（相似度检索 top_k=128）/ `hybrid` | ~30% |
| 终答管线 | 无 | 严格输出格式 + 确定性清洗函数 + 重试门 | ~20% |

## 行业痛点 (Why)

前沿模型容错性高，弱 harness 也能跑；但企业出于成本/隐私/私有化必须用 100B 级开源权重模型，这类模型对弱 harness **零容忍**。此前团队遇到失败只能归咎于「模型不行」，然后换更大的模型 / 加更多 prompt —— 无法定位到是工具选择、执行顺序还是答案格式的问题。

## 旧范式 vs 新范式

- **旧做法**：换更强的模型，或为每个 workflow 手写一套专用 harness / 后处理脚本。harness 是「一次性工程」。
- **新做法**：harness 是可声明、可组合、可跨 workflow 复用的配置面。同一个部署里，独立步骤走 code-first，依赖链走 function calling；工具目录先检索后选择；答案永远可被下游系统直接消费。

## 生产力影响 (How)

CUGA 在 GPT-OSS-120B 上、同一模型对比 LangGraph ReAct 参考实现，四项能力全部反超：

| 能力 | CUGA 首跑 | 参考实现 | CUGA 现状 |
|------|-----------|----------|-----------|
| BI APIs | ~20%* | 41.9% | **47.2%** |
| Tool Selection | 12% | 50.4% | **67.9%** |
| Multihop | 19% | 27.9% | **52.8%**（+24.9pp） |
| Multihop 多源 + 策略 | ~16%* | 18.7% | **33.4%** |

\* 为估算值。**关键发现**：多源+策略（能力 4）上 CUGA + GPT-OSS-120B（33.4%）反超 GPT-5.5 + ReAct（28.8%）。也就是说 harness 配置能部分弥补开源模型与前闭源前沿模型的差距，但**不能消除**（能力 1–3 上 GPT-5.5+ReAct 仍为 50.3% / 72.2% / 54.7%）。

## 采用成本

低。三个配置项写在 `src/cuga/settings.toml` 的 `[advanced_features]` / `[shortlister]` / `[final_answer]` 段，无需改模型、无需重训。需要 Python 3.12 + uv，支持 MCP / OpenAPI / Python 工具接入，可 Kubernetes 部署。

## 采用案例

- **企业自动化（CRM 类）**：`uv run cuga start manager --crm` 起本地管理台，配置策略、草稿测试后再发布版本。
- **VAKRA 基准**：8000+ 本地托管 API、62 个域、真实数据库，任务要求跨接口选工具、对齐 schema、传递中间输出、依据多源证据作答并遵守自然语言工具使用策略。

## 风险/局限

- 结果来自**单一 benchmark + 单一模型**，配置点贡献占比为估算（未单独消融每个配置点）。
- 能力 4 所有方案绝对分都低（28–33%），该能力属**未解决**状态。
- 部分数字为首跑估算值，横向对比需谨慎。
- 强 harness 只缩小差距，不能替代前沿模型。

## 核心线索

- 博客：https://huggingface.co/blog/ibm-research/cuga-lessons-from-vakra
- CUGA 代码：https://github.com/cuga-project/cuga-agent
- VAKRA 基准：https://github.com/IBM/vakra ｜ 论文 arXiv:2608.12282
- 发布时间：2026-12-01（配置化结论）｜ 当前状态：活跃
