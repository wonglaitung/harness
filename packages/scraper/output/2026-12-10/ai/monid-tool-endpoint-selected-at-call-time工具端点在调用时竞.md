# Monid — Tool-Endpoint-Selected-at-Call-Time（工具端点在调用时竞价选择）+ Settle-on-Raw-Envelope

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | 两条原创机制叠加：①「端点按调用时全目录排序」（报价+实时健康+p50/p95 延迟三元组作为路由输入）；②「计费在 raw response envelope 上结算，早于任何输出映射」——把「计费的是线路上真正回来的东西」写进架构，而不是写进合同。connector 从「适配器代码」降级为「声明式契约」 |
| 采用广度 | ☆☆/5 | 2,000+ 工具 / 72+ provider 已在目录内；但平台本身刚发布，尚未见第三方独立项目在其上构建 |
| 时间新鲜 | ☆☆☆☆/5 | GitHub trending 2026-12-10 当日 341 stars today，属首次进入公众视野 |
| 社区热度 | ☆☆☆/5 | GitHub trending TypeScript 日榜高位（341 stars today），有 Discord 与官方文档站 |
| **总体判断** | ✅ | **新范式（工具供应链层）** |

## 技术定义 (What)

Monid 是 Agent 工具层的「OpenRouter」：用统一 base URL + 单一 key 覆盖 2,000+ 工具、72+ provider（web 搜索与抓取、人与公司信息富化、社交平台、评论与行情、视频/图像/语音生成）。

核心机制两条：

1. **`discover` 在调用时排序，而不是在集成时绑定。** 它按「这次工作是什么」跨全部 provider 一次性排序整个目录，每条候选都带报价、实时健康度、实测 p50/p95 延迟，并额外给出「更便宜或更合适端点」的提示。「API 是在调用时对着所有可得供给选出来的，而不是几个月前被钉死在代码里、恰好当初集成了的那家厂商。」

2. **每个 connector 自声明计费模型，引擎在原始信封上结算。** 计费可以是按次固定、按返回结果条数、或按单位（千字符、视频秒数）。引擎在 cast 定的「raw response envelope」层结算，**早于任何 output mapping**——因此厂商报错、公司没匹配到、人没解析出来，这些都以「数据」形式正常完成并结算为零。

三个动词中 `discover` 与 `inspect` 免费，只有 `run` 计费。

## 行业痛点 (Why)

工具集成是 Agent 的供应链，却被写死在代码里：一家搜索 API 涨价、降级、下线，Agent 就得改代码重新发布。与此并行的是计费口径的失真——厂商按调用收费，但即使没返回任何有效数据也要付费；Agent 因此无法把「成本」纳入工具选择，只能在事后看账单。

Monid 把「选哪家供应商」从**编译期决策搬到调用期决策**，并把计费锚定在**真实返回物**上。

## 旧范式 vs 新范式

- **旧做法**：每接一家工具 API 写一套 client/adapter/执行路径；端点硬编码在代码里；计费由各厂商在自己账单里定义；Agent 既无法比较「这次任务哪家更划算」，也无法在返回为空时免单。
- **新做法**：connector 是一份声明式契约（provider 声明 identity / auth / usage model；endpoint 声明 request + input schema + timeouts + baseUrl），没有 client、没有 adaptor、没有 per-provider 执行路径。加一家厂商 = 一个 PR，合并后立刻进入所有人的 `discover`。调用时拿报价+健康+延迟做路由；引擎在 raw envelope 上结算，空结果零计费。

## 生产力影响 (How)

- **接入成本坍塌**：作者明说 connector 可以被 coding agent 自己写出来——「把 API 文档和这个 repo 指给它，加自家 API 就变成一个 PR」。工具供应链的扩张从工程任务变成文档任务。
- **Agent 侧接近零成本**：一个 base URL、一个 key。README 本身是写给 Agent 读的：抓 `https://monid.ai/SKILL.md` 存进 skill 目录，「剩下的它自己会做」。
- **成本进入决策函数**：per-call 的报价+延迟+健康三元组让 Agent 能在「够用」与「便宜」之间做真实权衡，这是此前工具层普遍缺失的一维。

## 采用成本

- **Agent 侧**：分钟级（一个 URL + key，或直接让 Agent 读 SKILL.md 自举）。
- **provider 侧**：需按 schema 写 TypeScript connector（纯 declare）；产品是「durable owned 资源」的（如电话号码）还要额外声明 resource 的存储快照形状、平台生命周期（verify/release/refresh）、live 视图与周期费率卡，复杂度显著高于普通 endpoint。

## 采用案例

- **TinyFish**：零成本实时 web 搜索 / 多 URL 抓取，声明 `UsageModelKind.FREE`，搜到的只是 snippet，需要全文时把 URL 送进它自己的 `/fetch`——这条「snippet 免费引流到 fetch 计费」的产品设计正是被声明式计费模型所允许的。
- **saperly 电话号码**：属于 durable owned resource 类，需声明资源生命周期与期费率卡，是「非一次性调用型工具」如何进入该框架的样板。

## 风险/局限

- **路由质量依赖报价与健康数据的可信度**：若健康检查滞后或延迟样本偏斜，调用时排序会给出错误选择，且这种错误难以在调用侧察觉。
- **「结算为零」的判定权在引擎**：vendor error / 未匹配 / 未解析这几类的边界由平台定义，provider 与 agent 双方都缺少第三方仲裁。
- **单一中介点**：所有工具流量经过同一 base URL，形成新的集中式依赖（既是便利也是单点）。
- **目录质量**：2,000+ 工具中若大量为低质或长期不健康的端点，discover 的排序噪声会削弱路由价值。

## 核心线索

- GitHub：https://github.com/monid-ai/monid
- 站点/文档：https://monid.ai · https://docs.monid.ai · https://monid.ai/tools
- Agent 自举入口：https://monid.ai/SKILL.md
- 首发来源：GitHub Trending（TypeScript, daily，2026-12-10，341 stars today）
- 发布时间：2026-12
- 当前状态：活跃 / 早期（trending 上升期）
