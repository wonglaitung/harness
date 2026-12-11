# Moss Inference（usemoss）

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | 把「检索」从 RAG 管道的外部跳点降级为推理网关的内置阶段：`indexes=[...]` 是请求参数而非控制台配置；模型与检索跑在同一批机器上。概念可命名为 **Retrieval-Co-Located Inference**（检索同机推理）。 |
| 采用广度 | ☆☆/5 | 尚未见第三方独立集成计数；但已覆盖 LiveKit / Pipecat / Vapi / ElevenLabs / Retell / LangChain / Vercel AI SDK 等主流 Agent 与语音框架的官方 recipe。 |
| 时间新鲜 | ☆☆☆☆☆/5 | 首个跨行业基准榜数据为 2026-12-01，SDK 版本迭代中（iOS v0.15.0 / c-sdk v0.31.0），发布 < 6 个月。 |
| 社区热度 | ☆☆☆☆/5 | GitHub Python trending **+516 stars/day**（2026-12-11）。 |
| **总体判断** | ✅ | **新范式（概念创新 + 时间新鲜 + 社区共鸣 三项满足）** |

## 技术定义 (What)

Moss Inference 是一个托管推理 API。请求里除了 model/input，可以额外写 `indexes=["my-index"]`：网关先在该索引里检索，把命中内容注入 prompt，然后由同机部署的 `moss/fastlane-1` 生成回答或发起工具调用。检索与模型共享机器，因此延迟是「合并」而不是「叠加」。SDK 也支持脱离 Inference、在自有进程内直接检索索引。

## 行业痛点 (Why)

实时语音 Agent 的延迟预算以百毫秒计，但标准 RAG 架构强行插入一次跨网检索往返和一次 prompt 重组；此外「到底是检索慢了还是模型慢了」难以归因，因为二者在不同服务上。索引作为部署期配置对象，也无法按请求（按租户、按场景）动态选择。

## 旧范式 vs 新范式

- **旧做法**：外部向量库 + 编排框架 + 两次网络往返；索引是控制台里的持久配置；RAG 质量与推理速度由两套独立系统分别调优。
- **新做法**：索引名是请求参数（可多索引、可按请求切换）；检索与生成同机同部署；模型针对这一形态专门调优，而非把通用模型塞进 RAG 管道。

## 生产力影响 (How)

- CALLM 基准（31 模型、跨医疗/法律/客服的模拟电话前台、确定性验证器校验工具调用与最终数据库状态）：`moss/fastlane-1` 第 1，pass^5 **64.5%**（第二名 Tell-1 53.9%，Claude Haiku 5.5 53.3%），pass@1 **78.1%**，首 token 中位延迟 **242ms**（Tell-1 358ms，Haiku 5.5 1.06s）。
- 落地形态：改 base_url + key 即可迁移，示例覆盖 LiveKit / Pipecat / Vapi / ElevenLabs / Retell 等语音栈。
- 附带能力：同一套 SDK 可在自有进程内直接检索索引，便于做混合架构。

## 采用成本

最低：注册拿 project id/key，改 base_url。无自建向量库、无编排层。成本在供应商依赖（网关与模型不开源）与数据出域（检索与生成都在其托管环境内）。

## 采用案例

- 语音 Agent 框架 recipe：LiveKit、Pipecat、Vapi、ElevenLabs、Retell。
- Agent 框架 recipe：LangChain、Vercel AI SDK、OpenAI Agents SDK。
- 浏览器任务：`POST /v1/tasks` 在云端浏览器中跑 Agent。

## 风险/局限

- 本仓库只有客户端、示例与集成，**网关与模型均不开源**，无法自托管、无法审计检索行为。
- 延迟数字是「中位首 token」，且第二名 Tell-1 的口径不同（非流式，为完整往返），跨模型比较需谨慎。
- 基准是单一厂商（Bluejay Labs）维护的 CALLM，非中立第三方；作者自己也提示 methodology 有局限。
- 许可证混合：SDK 为 PolyForm Shield（非 OSI 开源），仅 Go SDK 与既有贡献为 BSD-2。

## 核心线索

- GitHub：https://github.com/usemoss/moss
- 基准：https://research.getbluejay.ai/benchmarks/callm/leaderboard
- 首发来源：GitHub Python trending（2026-12-11，+516 stars/day）
- 发布时间：2026-12（基准数据 2026-12-01）
- 当前状态：活跃（SDK 快速迭代）
