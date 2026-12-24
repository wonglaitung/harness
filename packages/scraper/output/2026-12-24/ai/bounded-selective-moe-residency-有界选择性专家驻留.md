# Bounded Selective MoE Residency (有界选择性专家驻留)

## 技术定义 (What)
Inferrax 在 Apple Silicon 上用"路由先行 + 有界 SLRU 专家板池"来跑 MoE：不把整个模型加载进统一内存，而是只读 mmap 各 shard，先用 ~0.8ms 的 Metal router 算出 top_k 专家 ID，只对缺失专家发起多线程存储读，GPU attention 与共享 FFN 并行；热专家固定在固定大小的 Metal slab 池里，一次性 prefill 扫描的专家干净驱逐、不碰 macOS swap。结果是 95B-A7B MoE（磁盘 46.55 GiB、每层 512 个路由专家、每 token 只激活 10/512 = 1.95%）在 23.19 GiB 物理内存里驻留运行。

## 行业痛点 (Why)
本地跑大 MoE 时，常规 runtime 全量加载或 mmap-fault 整个模型：MLX 跑 95B-A7B 要 42.6 GiB，直接爆掉 32–36 GiB 的 M5 Pro，即使在 64 GiB M5 Max 上也多出 +5.2 GiB swap。而真实会话的专家工作集高度偏斜——超过一半的 checkpoint 根本不需要离开 SSD。内存被"可能用不到"的专家占满，是本地大模型的实际天花板。

## 旧范式 vs 新范式
- **旧做法**：全模型驻留 / 全量 mmap：先算内存够不够装下整个 checkpoint，装不下就换机器或量化降级；换机器 tonic 为瓶颈。或者依赖 llama.cpp / MLX / Python 运行时栈。
- **新做法**：把内存看成**有界缓存而非镜像**：内存只保留被路由选中的少数专家（固定上限的 SLRU slab 池），其余留在 SSD 按需读；并且完全不经过 Python / MLX runtime / llama.cpp，Rust + Metal 4.1 直读 SafeTensors。内存上限成为可拨参数（--expert-cache-mib 19456 / 16384 / 12288 → 23.19 / 20.3 / 16.1 GiB），吞吐优雅降级而不 OOM。

## 生产力影响 (How)
36 GiB 的 M5 Pro 笔记本就能 hosting 95B-A7B MoE，且在 23.19 GiB 下仍比全 RAM 的 Apple MLX 快 1.55×；Qwen4-35B-A3B 配 MXFP4 DFlash2 投机解码达 275 tok/s（greedy parity 精确一致）。自带零依赖 OpenAI + Anthropic HTTP/SSE 服务，`ANTHROPIC_BASE_URL` 直接接 Claude Code。"本地够用阈值"被重新定义：不再是"能不能装下"，而是"能不能在一个 cache budget 内蒙对路由工作集"。

## 采用成本
Apple Silicon macOS only；需要 Rust 工具链（cargo build --release --locked）。学习成本主要在调 --expert-cache-mib 与看 telemetry（内置 Braille HUD 实时显示吞吐/内存/子系统仪表）。inference-only、text-only runtime（多模态附件被规约为确定性占位符以保住 prefix caching）。

## 核心线索
- GitHub：https://github.com/erfanzar/inferrex
- 来源：https://github.com/erfanzar/inferrex
- 发布时间：2026-12-24
