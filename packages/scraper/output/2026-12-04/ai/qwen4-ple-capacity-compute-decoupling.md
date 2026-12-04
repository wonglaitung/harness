# Qwen4-35B-A3B — PLE 容量与计算解耦 (Per-Layer Embedding)

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | 引入新术语 **Per-Layer N-gram Embedding (PLE)**：约 20.5B 参数的大表挂在第 2 层，每 token 只读 16 行。参数量 ≠ 计算量 ≠ 显存带宽 |
| 采用广度 | ☆☆☆☆/5 | Day-0 支持 transformers、llama.cpp、vLLM、SGLang、MLX、Ollama、unsloth、LiteRT-LM——近十家推理栈同时接入 |
| 时间新鲜 | ☆☆☆☆☆/5 | 2026-12-04 发布，当天 |
| 社区热度 | ☆☆☆☆/5 | HN 736 分；架构预览版 Qwen3.8-Flash-Next 已积累社区生态 |
| **总体判断** | ✅ | **新范式（概念创新 + 采用广度 + 时间新鲜 + 社区共鸣）** |

## 技术定义 (What)

Qwen4-35B-A3B 是原生多模态 MoE 模型：~35B 主参数、~3.8B 每 token 激活参数，外加一个 **~20.5B 的 Per-Layer Embedding (PLE) 表**（合计 ~56B）。

PLE 表挂在第二个 decoder 层，存了 1000 万条 bigram/trigram。每个 token 只读 **16 行**：8 行编码「最近两个 token」，8 行编码「最近三个 token」。这 16 个 embedding 拼接后被门控注入四条残差流，再用短卷积混合邻近模式。

结构上还有两个新意：
- **10 × (3×Gated DeltaNet → MoE, 1×Qwen Sparse Attention → MoE)**：线性注意力负责固定大小记忆，稀疏注意力（indexer 按 4-token 分组、每 query 选 ≤512 组、上限 2048 token）负责精确回看
- **四路残差流 + 门控残差**：每 token 起始复制成 4 份残差流，块前用学习门混合成单输入，块后每流各自缩放加回

## 行业痛点 (Why)

传统 scaling 三角是「参数、计算、显存」绑死的——要更强的模型就要更贵的前向。稀缺知识（专有名词、代码标识符、长尾事实）恰恰最占参数，却最不需要深度计算。

## 旧范式 vs 新范式

- **旧做法**：想加知识就加参数 → 计算量同比上涨；embedding 只是输入层的一次查表。
- **新做法**：把「容量」下沉为查表（PLE 只读 16 行，几乎不耗算力），把「计算」留给 MoE 的 8+1 个专家。**容量与计算彻底解耦**。

## 生产力影响 (How)

- 35B 级别的激活开销，打出对标更大模型的表现（官方称可比 Qwen3.8-Flash-Next，部分任务更优）
- 1M 原生上下文 + Gated DeltaNet 的固定记忆 → 长序列 cache 占用大幅下降
- `reasoning_effort` 四档（xhigh/high/low/off）+ MTP drafter（GGUF/OMLX），成本可按任务调

## 采用成本

- 时间：`pipeline("image-text-to-text", ...)` 一行跑通；day-0 全栈支持
- 硬件：本地需约 56B 参数的存储与带宽（PLE 层是内存压力点，不是算力点）
- 许可：Apache-2.0，商用无阻

## 采用案例

- **llama.cpp / Llama App**：本地部署路径已通
- **vLLM / SGLang / TokenSpeed**：生产级 serving 配方齐备
- **unsloth / MLX / LiteRT-LM**：微调与端侧路径覆盖

## 风险/局限

- **PLE 是显存/带宽陷阱**：20.5B 参数在第二层，若调度不当会成为瓶颈；「参数量少」不等于「好部署」
- **512 组 / 2048 token 的稀疏预算**是硬上限，超长程精确检索仍有边界
- **benchmark 多为自报**（Work360 为内置基准），第三方复算尚待跟进
- 社区对 Qwen4 架构的创造力集中于本地自托管，云端生产验证样本仍少

## 核心线索

- 模型卡：https://huggingface.co/Qwen/Qwen4-35B-A3B
- HF 博客：https://huggingface.co/blog/qwen4
- HN 讨论：736 分
- 发布时间：2026-12-04
- 当前状态：活跃（发布当天）
