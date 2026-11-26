# Agentic Algorithm Engineering (AAE) — 可证伪假设门控的补丁优化

## 技术定义 (What)
AAE 是海德堡大学算法工程组提出的方法学：把「算法工程循环」（设计→分析→实现→实验）交给自主 Agent。每个实验前必须先写下可证伪假设（"改 X 会让指标改善约 Z%，因为…"）并预测效应大小方向；每次改动后必须跑与用户预先约定的正确性断言（如逐位一致输出）；只有「既更快又仍然正确」的补丁才被 Git 保留，否则回滚。每次会话产出三类可审计物：patches/ 下每个被接受改动对应一个编号补丁、report/ 下一份 PDF（指标轨迹 + 每个假设一页：直觉/预测/测量/裁决）、以及进入共享 knowledge-base 的经验条目。Agent 在下次会话开始前先读知识库。

## 行业痛点 (Why)
现有自动代码优化 Agent（autoresearch、AlphaEvolve/OpenEvolve/ShinkaEvolve）只能优化「单个训练脚本」或「被评估器打分的代码块」，且以评估器分数为唯一正确性判据。真实生产代码库里，性能优化最危险的不是「不够快」，而是「静默改错」——例如把最小割改快 8 倍却让图分割结果变了。同时 Agent 的优化过程不可复现、不可审查，人无法判断哪一步是好运气。

## 旧范式 vs 新范式
- **旧做法**：让 Agent 反复试错跑 benchmark，指标变好就保留。正确性靠评估器分数间接保证，过程只有一个日志文件；改动混成一个大 diff，无法逐条 review 或回滚。
- **新做法**：实验前强制可证伪假设 + 预测效应量；每次改动后跑用户签字的正确性断言；一个被接受的改动 = 一个可独立 review 的编号补丁；会话结束产出 PDF 报告让人类审计推理链条。跨会话共享知识库，把「经验」变成可累积资产，而不是每次从零开始搜索。

## 生产力影响 (How)
已被用于 7 个真实开源代码库并触发上游发版，全部保持正确性断言通过：VieCut（精确最小割）8.9x 加速且每个割不变、并解决大割图 OOM；KaHIP kaffpa（图分割）122 次实验 / 69 个假设 / 41 个补丁 / 总共 3.9x 加速且分区质量不变；KaHIP ultra 割更小 2.2%；Hochbaum 伪流最大流 3.0x（164 个 DIMACS 实例逐一验证流值）；FREIGHT 1.82x（逐位一致）；ParHIP MPI 1.61x（字节一致）；相关性聚类 1.24x。对开发者意味着：性能优化从「碰运气的 prompt 循环」变成「有假设、有断言、有报告」的工程交付。

## 采用成本
Claude Code 一行安装（/plugin install aae --marketplace CHSZLab/AgenticAlgorithmEngineering）；Codex 用 scripts/install_codex_skill.py；其他 Agent 按 AAE.md 手工执行。真正的成本在「前期对齐」：必须先把 benchmark、指标、正确性断言、预算四项与 Agent 谈定——这一步无法省略，也正是质量的来源。10 分钟 quickstart 可先验证。

## 核心线索
- GitHub：https://github.com/CHSZLab/AgenticAlgorithmEngineering
- 来源：https://chszlab.github.io/AgenticAlgorithmEngineering/
- 发布时间：2026-11-26
