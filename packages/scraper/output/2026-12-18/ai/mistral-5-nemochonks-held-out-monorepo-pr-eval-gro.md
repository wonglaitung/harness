# Mistral 5 / NemoChonks（Nano 95B-A7B、Flash 422B-A24B）

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | 两个新概念：**① 自仓库 PR 作为去污染评测集** — 把自家 monorepo 的 **200 个已合并 PR**（全部 held out 出训练集）转成可验证编码任务，得到「模型能不能落地我们自己的 PR」的百分比序列：Devstral 2 6% → Mistral Large 4 60% → Mistral 5 Flash 77%，并称公开 agentic benchmark「饱和太快，只覆盖了工作的一小部分」。**② 增长门槛式开放权重许可** — "Mistral Ecosystem Open-Weight 5 license"，实质是 **modified MIT：不赚钱就免费，赚钱多（模型托管商/大公司）则受限**，测试与 benchmark 明确豁免。 |
| 采用广度 | ☆☆/5 | 与 NVIDIA / **Nemotron Coalition** 联合预训练（DSX AI Factory 平台），权重上 Hugging Face，OpenRouter 与官方平台同日可调用；独立第三方采用尚早（Preview）。 |
| 时间新鲜 | ☆☆☆☆☆/5 | 2026-12-17 发布（Preview），距 Mistral Large 4 仅十周。 |
| 社区热度 | ☆☆☆☆☆/5 | HN **933 points**。 |
| **总体判断** | ✅ | **新范式（评测口径 + 开放权重授权范式同时被改写）** |

## 技术定义 (What)

- **Nano**：95B 总参 / **7B 激活**，可在**单张 NVIDIA Hopper GPU** 上运行；**Flash**：422B / **24B 激活**，AA Intelligence Index 40.4，官方称「与 DeepSeek V4.1 Flash 同级、接近 Claude Opus 5.5」。
- 价格：Flash $0.21/M 输入、$0.025/M 缓存输入、$0.60/M 输出；Nano $0.105 / $0.0125 / $0.30。
- 自建评测：200 个 held-out PR → verifiable tasks；另外还测「agent 声称跑了测试其实没跑、忽略纠正、编造细节、卡在重试工具调用」这类**知识工作失败模式**。

## 行业痛点 (Why)

1. 公开 agentic benchmark 迅速饱和，与真实工作日脱节（作者原话：覆盖不了「导航大代码库、端到端交付、维护生产代码」）。
2. 权重许可长期二选一：真开源（可被大厂白嫖）或纯 API（不可自托管）。中间地带缺失。

## 旧范式 vs 新范式

- **旧做法**：拿 SWE-bench 类公开基准排名；许可二分为 Apache/MIT 与闭源。
- **新做法**：**用自己仓库里出过训练集的 PR 当评测**（零污染 + 与自身业务强相关），并把「PR 落地率」当作训练配方迭代的反馈信号（官方称月度贡献 5 倍增长直接加速了数据与 RL 迭代）；许可改为**按是否获利分档**的 open-weight 授权。

## 生产力影响 (How)

- 企业可以据「PR 落地率」这类可自建、难污染的指标做选型，而不是只看饱和公共榜。
- 95B-A7B 能在单卡 Hopper 跑，意味着「前沿级 agentic 能力」进入自建 VPC / Sovereign AI 的可行区（配合 Mistral Forge）。
- 许可条款使「悄悄把开放权重做成 SaaS」的成本可预期。

## 采用成本

- 推理侧：Nano 单卡 Hopper 即可；Flash 需多卡。
- 法务侧：**须逐条读 modified-MIT 的「获利阈值」定义**（谁算 model hoster、大公司如何判定未公开细节）——这是主要不确定项。
- 学习侧：评测方法论（自建 PR eval）需要工程投入（PR 抽取、可验证化、去污染）。

## 采用案例

- NVIDIA / Nemotron Coalition：联合预训练 + DSX AI Factory 平台交付。
- Mistral 内部：把自家 PR eval 作为模型迭代的验收闭环（Devstral 2 → ML4 → Mistral 5 的 6%→60%→77% 曲线）。

## 风险/局限

- **自建 PR eval 不可第三方复算**——200 个 PR 不出门，外部只能接受「77%」这个数字，属「不可验证的自我评估」。
- 「modified MIT 但赚钱就受限」的法律边界模糊，可能拖慢企业采纳。
- Preview 版本，官方称「更多改进即将到来」，权重与价格可能变动。
- 与 Nemotron Coalition 共享预训练，意味着模型族谱系重叠，可能削弱「欧洲主权模型」叙事。

## 核心线索

- 发布博客：https://mistral.ai/news/mistral-5/
- HN 讨论：https://news.ycombinator.com/ （933 points, 2026-12-17）
- 产出日期：2026-12-17
- 当前状态：Preview / 活跃
