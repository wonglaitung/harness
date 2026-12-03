# Prelude 9B (OpenEuroLLM) — Checkpoint-Complete Sovereign Release（检查点完整的全栈主权发布）

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | 把「开源」的定义从「open-weight」推进到 **checkpoint-complete**：base + pre-anneal + post-anneal + 中间检查点 + 训练数据 + 训练配置/代码 + W&B 日志 + 评测结果，全 Apache 2.0 一次交付。架构上刻意不创新（对齐 Qwen 3），创新全部压在「发布契约」上 |
| 采用广度 | ☆☆/5 | 欧盟联盟 + 公共超算 CINECA Leonardo（1024 GPU）背书，但生态集成尚未开始；与 Qwen 3 架构对齐降低了后续被工具链接纳的门槛 |
| 时间新鲜 | ☆☆☆☆☆/5 | 2026-12-03 发布（1 天内），HN 当日 513 points |
| 社区热度 | ☆☆☆☆/5 | HN 513 points，为当日 AI 类最高分之一；属「地缘 + 开源治理」双重话题型共鸣 |
| **总体判断** | ⚠️ | **观察中：概念创新 + 时间新鲜 + 社区共鸣三项达标；缺「采用广度」，需观察是否有第二个联盟/机构跟进同一发布契约** |

> 判定说明：按技能标准（须同时满足 ≥2 点），本项满足 3 点，属**合格新范式候选**，但因采用广度未成立，标记为「观察中」而非「已确认」。

## 技术定义 (What)

Prelude 9B 是欧盟 OpenEuroLLM 联盟的第一个正式模型。它的「新范式」不在架构——架构上它**刻意不创新**：36 层 dense decoder-only、untied embeddings、RoPE、WSD 学习率调度，基本照抄 Qwen 3。创新全部压在**发布契约**上：一次性放出 base 权重、pre-anneal 与 post-anneal 检查点、中间检查点、训练数据目录与打包代码、训练配置、完整代码、W&B 训练日志、以及全套评测分数与可视化，全部 Apache 2.0。

训练侧：在欧盟超算 Leonardo（CINECA）上用 1024 张 GPU 训练约 10T token；自训 256k SentencePiece BPE 分词器（另提供 128k 变体）覆盖 35 种语言；训练时上下文 4K，后扩展至 256k。数据混合为 80% 英语/数学/代码 + 20% 其余欧洲语言，来源含 DCLM、Nemotron-CC、FinePDFs、HPLT 3.0、Starcoder、Olmo-mix、MegaMath、FineMath。

## 行业痛点 (Why)

**「开源权重」已经通胀。** 绝大多数所谓 open model 只给最终权重：训练数据不给，中间检查点不给，日志不给。后果有三：

1. **科学复现不可能**——你只能对比终点，无法研究训练动力学（annealing 到底带来了什么）。
2. **污染检测不可能**——benchmark 泄漏无法回溯，因为没人知道训练集里到底有什么。
3. **主权可控性为零**——数据、算力、权重全在别国司法管辖下，「开放」只是使用权的开放，不是**控制权**的开放。

同时欧洲在基础模型上系统性缺席，而 AI Act 的合规要求（数据溯源、可审计）恰恰需要「能看清训练过程」的模型——这在只发权重的生态里是个死结。

## 旧范式 vs 新范式

- **旧做法（open-weight）**：放出最终权重 + 一篇论文描述训练。数据靠猜，过程是黑箱，复现靠信任。开源的程度以「能不能下载到 .safetensors」衡量。
- **新做法（checkpoint-complete）**：放出**可重跑的完整训练轨迹**——每个 anneal 阶段、每个中间点、每份数据配比、每条 loss 曲线都可下载核对。开源的程度以「能不能从 Init 重跑到 Final」衡量。且模型由联盟 + 公共超算 + 公共资金共同持有，而非单一公司资产。

另有一个角色切分上的新做法：Prelude 明确声明自己是 **base model, not an assistant**——未做指令微调、未对齐、未安全过滤、无拒答行为、不应直接当聊天机器人部署，知识截止 2025 年底、无工具调用。这把「研究基座」与「产品助理」两个角色干净地切开了，而不是含糊地让 base 权重被误当中立无害的聊天模型。

## 生产力影响 (How)

- **研究者**：终于能做「训练动力学」研究——anneal 前后能力如何涌现、数据配比如何影响多语言能力。中间检查点的存在使「能力出现的时间点」成为可测量对象。
- **企业/合规**：Apache 2.0 + 完整数据谱系 = 可审计的合规路径，尤其对应欧盟 AI Act 的数据溯源要求。
- **工程师**：36 层 dense / 9B 是单机多卡微调的甜点尺寸；且与 Qwen 3 架构对齐意味着 transformers / vLLM / SGLang 零改动即可跑。

## 采用成本

- **推理**：零门槛，transformers / vLLM / SGLang 开箱。
- **产品化**：高。它是 base model，要变成可用产品必须自行 SFT + 对齐 + 安全缓解——这部分成本远高于直接调用一个 instruct 模型。instruct 版本当时标注为 WIP。
- **复现级使用**：需要联盟级算力（1024 GPU × 10T token），个人/小团队不可行。真正吃满「checkpoint-complete」价值的门槛极高。

## 采用案例

- **OpenEuroLLM 联盟自身**：作为「a new model family」的开篇音符，后续 instruct 版本将在数周内释出。
- **第三方**：暂无已知集成者，这是本项最大的不确定性。

## 风险/局限

- **能力定位诚实但不利**：官方自述「在去污染的英语基准上，与同规模其他全开放模型大致相当」——即没有能力突破，卖点纯粹是开放性。
- **性能不均**：高资源语言最强，低资源语言「流畅不等于准确」。
- **base-only 的误用风险**：虽已声明不应直接部署为 chatbot，但 base 权重一旦公开，被下游草率套壳上线几乎不可避免。
- **地缘叙事可能反噬**：作为「欧洲主权 AI」符号，容易被政治叙事裹挟，技术评价被立场覆盖。
- **「采用广度」为最大短板**：checkpoint-complete 若只有一家联盟执行，它就只是一个机构的发布风格，而非行业新标准。

## 核心线索

- 博客公告：https://openeurollm.eu/blog/prelude-announcement
- 模型：https://huggingface.co/openeurollm/prelude-base
- 代码与日志：https://github.com/OpenEuroLLM/oellm-autoexp
- 训练数据目录：https://github.com/OpenEuroLLM/training-data-catalogue
- 评测框架：https://github.com/OpenEuroLLM/oellm-eval
- 发布时间：2026-12-03
- 当前状态：base 已发布（instruct WIP，数周内）；HN 513 points
