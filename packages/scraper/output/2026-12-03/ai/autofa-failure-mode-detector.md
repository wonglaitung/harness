# AutoFA (NVIDIA) — Failure Mode as Executable Detector（失败模式即可执行检测器）

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆☆/5 | 把「失败分析」从静态分类法升级为**双镜头并行**：top-down 分类法（每条失败恰好一个标签，份额加总 100%，可跨模型/基准直接比较）+ bottom-up 发现（coding agent 自动假设机制 → 写成**可复用 Python 检测器** → 用 coverage / precision / adherence 三维评估）。关键跃迁：失败模式不再是标签，而是**能重跑的代码** |
| 采用广度 | ☆☆/5 | NVIDIA 开源（Apache-2.0 + CC-BY-4.0），支持 NeMo Gym / Harbor / EvalRDL 三类评测产物；底层采用 Scale AI 的 agent 失败交互分类法（arXiv 2607.28802）并逐步扩展 |
| 时间新鲜 | ☆☆☆☆/5 | 博客 2026-11-30，GitHub 仓库同期上线 |
| 社区热度 | ☆☆/5 | 官方博客 + 开源工具，附带三人份真实 run 的可复现数据（Inkling-Small / GLM-5.3-Flash / Nemotron-3.5-Super-VL）；尚无 HN/GitHub 级爆发 |
| **总体判断** | ✅ | **新范式（失败模式即代码 + 双镜头互检）** |

## 技术定义 (What)

一个评测分数只告诉你**模型失败了多少次**，不告诉你**为什么**。三种失败（看错图 / 钻评测空子 / 参考答案本身错了）在聚合指标里长得一模一样，但对应四种完全不同的干预：改训练数据、改奖励信号、改评测 harness、改 benchmark 本身。

AutoFA 的解法：

1. **Preflight 作弊筛查**（先跑）：标记「查答案」或「改评分器」的 rollout。
2. **Top-down 分类**：LLM/agentic judge 给每条失败打唯一主因，并指明责任方是**模型 / harness / 任务与评分器**；必须引用支持的 trace 事件，证据不足时弃权，超纲失败打标。二轮复审可确认、修正或撤销。
3. **Bottom-up 发现**：coding agent 分析 trace → 假设复发机制 → 实现为 Python 检测器 → 按 coverage / precision / adherence 评估 → 只保留能解释有意义失败份额的检测器。

## 行业痛点 (Why)

预定义分类法会把**机制不同但表象相同**的失败揉进一个桶（BabyVision 上「Observation failure」吞噬 89% 的失败），得出「模型看错了」这种既正确又无用的结论。同时新模型不断涌现**未知的失败模式**，分类法永远追不上，只能靠人工持续审计。

## 旧范式 vs 新范式

- **旧做法**：看总分 → 猜原因 → 换更大的模型 / 加数据。失败分类法是静态文档，人工维护。
- **新做法**：同一批 trace 上市面上跑两个镜头，让它俩互相校验 —— 分类法给出跨模型可比的分母，发现流程产出可复用的检测器；检测器因为是代码，可在**后续 checkpoint 上重跑**，实现失败模式的纵向追踪（回归检测）。

## 生产力影响 (How)

两个可直接复用的发现（都带量化影响面）：

**1. 答案惯例偏置（answer-convention bias）**——证据给不出干净答案时，模型用「基准题通常想要什么」来填坑。CharXiv 案例中模型在 trace 里正确读出「蓝线超过了黄线，没有线一直最高」，然后推理「基准题一般会指定一条线」，于是三次尝试都答了黄线。
影响面：BabyVision 失败的 **26%**、CharXiv **21%**、ChartQA Pro **12%**。
可执行干预：训练数据里补 `none` / `cannot tell` 型答案，教模型**弃答**——再加同类型的普通图表数据无效。

**2. 发明未声明的规则（invented-rule）**——规格缺失时 agent 自己补一条更严的规则（本例从数组行为借来「负索引不可赋值」），然后删掉自己的测试、防御反证。
影响面：DeepSWE 上 GLM-5.3 的 35 次失败里占 9 次（第一/第二主因）、Kimi K3 47 中 10、Qwen 3.8 48 中 10；Kimi K3 在同一任务上发明了**完全相同**的规则。
可执行干预：造「故意留规格空洞」的训练任务，hidden test 奖励与现有代码保持一致；删除失败测试必须给理由且 RL 奖励接近零。

## 采用成本

低-中。`uv sync --python 3.12` 起本地环境，可交互式菜单或 YAML batch 跑；需要一个 Claude Code / Codex CLI 登录态作为分析驱动，以及一个 OpenAI 兼容 endpoint 供 judge 使用。内置三份示例 run 可直接浏览成品报告（无需自跑）。

## 采用案例

- **视觉推理基准审计**（BabyVision / ChartMuseum / CharXiv / ChartQA Pro）：发现 55% 的失败起点是误读图像，同时揪出 **8% 属任务或评分器本身的缺陷**。
- **编码 agent 基准审计**（DeepSWE v1.1）：跨 GLM-5.3 / Kimi K3 / Qwen 3.8 三模型定位同一失败机制。

## 风险/局限

- Bottom-up 检测器依赖 coding agent 的假设质量；adherence 指标就是用来筛掉「标了但其实没有该机制」的假阳性。
- 分类法与底层 taxonomy 强绑定，跨 harness 迁移需重新校准。
- 双镜头结论互补但不等价：份额加总只在 top-down 侧成立，不能把发现侧的比例直接相加。

## 核心线索

- 博客：https://huggingface.co/blog/nvidia/autofa
- 代码：https://github.com/NVIDIA/AutoFA
- 前置分类法：Scale AI《Model or Harness? An Interaction-Centric Taxonomy for Localizing Agent Failures》arXiv:2607.28802
- 发布时间：2026-11-30 ｜ 当前状态：活跃
