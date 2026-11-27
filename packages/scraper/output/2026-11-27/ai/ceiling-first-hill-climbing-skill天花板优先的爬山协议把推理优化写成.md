# Ceiling-First Hill-Climbing Skill（天花板优先的爬山协议：把推理优化写成 Agent 可执行的实验纪律）

## 技术定义 (What)
一个 `SKILL.md` 形态的 Agent 技能，用于在任意硬件、任意量化下对本地 LLM 服务的推理速度做爬山优化。它不提供"调参清单"，而是固化一套实验协议：①先由模型自行从带宽/FLOPs 推算理论天花板（bytes/token ÷ bandwidth、FLOPs/token ÷ 50% peak），提前判断目标是否"高于物理"；②每次只改一个变量；③每个候选配置必须夹在两次对照之间（control → candidate → control），只有同时优于两侧对照且其他指标不回退 >3% 才接受；④所有结果（含失败与死胡同）写入 ledger；⑤通过长上下文 needle 检索与并发全 KV soak 门禁后才宣布胜出；⑥最后钉住干净构建的镜像摘要再发布。附带 engine-agnostic 的 bench.py / ceiling.py / queue.sh。

## 行业痛点 (Why)
推理优化高度依赖专家经验与试错，成果以散落的 flag 组合和博客结论存在，无法复现、无法迁移到新硬件，且极易被 ±5-10% 噪声骗过——单次跑赢就宣布获胜的做法普遍存在。同时人肉调优往返成本高（读文档、试错、重跑），多数团队干脆放弃调优，接受默认配置的显著性能损失。

## 旧范式 vs 新范式
- **旧做法**：人肉调参：读文档/论坛找 flag、改一个跑一次、凭印象判断变快还是变慢、写博客给出一组"最佳配置"。天花板未知，噪声与真实提升混为一谈，失败尝试不留档。
- **新做法**：把方法论编码成 Agent 可执行的技能：Agent 先算理论上限（知道 53 tok/s 是好还是差、100 tok/s 是否可能），再按"天花板差距 × 成功可能性"排序选择杠杆，用序列化队列插入交错对照跑 A/B/A，全部落账本，最后经门禁与钉版本发布。人类不再逐轮驱动，而是审阅账本与最终构建。

## 生产力影响 (How)
实测可复现收益：RTX PRO 6000 单卡上 Inkling 2 Mini 单用户 decode 136 → 190.6 tok/s（+40%），8 用户聚合 ~570 → 716 tok/s（+26%），贪心输出字节一致；Intel Arc B390 上 decode 43.6 → 53 tok/s、prefill 256K 2.1×、启动 113 → 43s、KV 从 264K tokens 扩到 4×256K；4×H200 NVL 上从"高负载崩溃"到 229.1 tok/s decode / 17,546 tok/s prefill 且六项门禁全过。这意味着一个下午的 Agent 自主实验即可替代数周专家调优，且过程可审计。

## 采用成本
低-中。技能本身可直接 `cp` 到 `~/.claude/skills/`，也可用 `PROMPT.md` 喂给任意模型。真实成本在算力：示例实验约 5 小时 / 2×H200 ≈ $50；RTX PRO 6000 Job 与同型 Endpoint 均为 $2.75/h。需要一块可跑目标模型的硬件与 OpenAI 兼容服务端。

## 核心线索
- GitHub：https://github.com/sybil-solutions/inference-optimisation-skill
- 来源：https://huggingface.co/blog/inkling-2-mini-inference-hillclimb
- 发布时间：2026-11-27
