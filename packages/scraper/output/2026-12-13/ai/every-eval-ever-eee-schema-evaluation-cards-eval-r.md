# Every Eval Ever (EEE) schema + Evaluation Cards — Eval-Run Provenance as the Reported Unit（评测溯源单元：被报告的不是"分数"，而是"一次可复算的评测运行"）

## 技术定义 (What)
EEE（Every Eval Ever）是 EleutherAI/evaleval 社区推动的评测运行记录 schema，把一次评测的"设置"（任务子集如何选取、prompt 跑一次还是多次、用了哪个模型当裁判与模拟用户、生成参数）与"结果"绑定为同一个可归档对象；Evaluation Cards 则是其人类可读呈现层（eval.cards）。2026-12-09 欧盟委员会发布《Evaluating AI Models for Harmful Manipulation》，CeSIA、Apart Research、Transluce、Equistamp、Prolific、FAR.AI、Princeton 七家机构参与，首发的 16 个基准（共 19 个 / 10 类风险场景，含 APE、SocialHarmBench、PersuSafety、AgentHarm、MASK、PARROT、PANDER、ELEPHANT）全部以 EEE schema 公开，并在 eval.cards 上按 EU AI Act 与 GPAI Code of Practice 的报告要求陈列。核心主张：没有设置细节的分数不可比较、不可复现、不可审计。

## 行业痛点 (Why)
同一模型在同一个 benchmark 上的分数会因 prompt 次数、任务子集、裁判模型不同而大幅漂移，但论文/榜单只报一个数字。监管方（EU AI Office）需要审计"这个分数是怎么来的"，采购方需要比较不同供应商的评测，而重跑大型多轮评测的成本高到不可行——于是所有下游都只能信任一个无法验证的数字。

## 旧范式 vs 新范式
- **旧做法**：榜单只发布 leaderboard 分数（一个数字 + 排名），方法论写在 PDF 附录里，schema 由各家自定。跨榜比较靠人工阅读，复现靠猜。
- **新做法**：评测的最小公开单元是"运行记录"（run）：schema 化的设置字段 + 结果 + 产物指针，可被机器聚合、被监管直接引用、被第三方在同等设置下重放。分数只是该对象的一个字段。

## 生产力影响 (How)
对做模型选型和合规的团队：不必重建评测栈就能引用官方审计过的设置；把"我们的模型在 X 上是 Y 分"升级为"在下列设置下为 Y 分"，避免跨榜误比。对评测开发者：只需对 EEE schema 输出，即可被 eval.cards 与监管文档链路消费，一次投入多路复用。

## 采用成本
低-中。已有 Inspect AI 评测（如 inspect_evals）可直接映射到 EEE schema；自研评测需补齐设置字段（重复次数、子集选择、裁判模型）。无需付费，schema 与卡片均公开。

## 核心线索
- GitHub：https://github.com/cekura-ai/cekura-bench
- 来源：https://huggingface.co/blog/evaleval-eu-ai-office
- 发布时间：2026-12-13
