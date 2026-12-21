# chonk.cpp — VRAM-Exceeding MoE Decode with Receipted Benchmarks

## 技术定义 (What)
llama.cpp 的 CUDA 扩展，专门解决「稀疏 MoE 权重总体积远超 GPU 显存」时的解码问题。三层机制：① 高频专家常驻显存，其余专家经 PCIe 流式填充，并与计算重叠；② MTP-2 投机解码加速；③ 循环状态模型的「紧凑递归状态回滚」，让投机解码在被拒时能以极小状态成本回退。另有一个工艺层面的新东西：所有 benchmark 结果以 JSON「收据」（docs/receipts/*.json）逐主机、逐 commit 留档，并写进版本发布，使「某个数字是从哪台机器、哪个 commit 跑出来的」可复算。

## 行业痛点 (Why)
MoE 的「总参数巨大、激活参数小」让纯显存方案装不下（95B 模型 49.72 GiB 权重 vs 24GB 消费者显卡），而纯 CPU offload 慢到不可用。此前只有二选一：换大卡，或者接受几 tok/s。chonk.cpp 把第三条路（显存外专家缓存 + PCIe 与计算重叠）做到可用速度。

## 旧范式 vs 新范式
- **旧做法**：旧做法：MoE 大模型必须全量驻留显存，或者退回 `--cpu-moe` / `-cmoe` 的 CPU 卸载，24GB 卡上 35–37 tok/s；benchmark 结果以图片和口头描述传播，无法核对是哪台机器、哪个 commit。
- **新做法**：新做法：把「显存」当成专家的缓存层而非存放处 —— 热专家留 VRAM、冷专家经 PCIe 按需填充并与计算重叠，配合 MTP-2 投机解码与递归状态的回滚，同机同权重下 24GB RTX 3090 从 37.2 → 91.3 tok/s（2.45×），prefill 从 764 → 1,533 tok/s（3.61×）；性能主张随版本附带 JSON 收据。

## 生产力影响 (How)
让 95B-A7B 级别的 MoE 模型可以在 12–32GB 的消费级显卡上以 100+ tok/s 解码（RTX 3090 108.2 tok/s 多样化文本 / 119.3 tok/s 短代码；RTX 5090 122 tok/s）。对本地推理、隐私敏感部署、单机实验者意义直接：不必为跑一个大 MoE 而采购 96GB 卡。另「benchmark 收据」这一做法降低了社区复现与对账成本。

## 采用成本
低。release 提供 CUDA 12.8 与 Vulkan 构建（Linux 一行脚本 / Windows PowerShell），附 SHA256SUMS 校验与回滚。权重需另行下载（49.72 GiB target + 1.80 GiB draft），配 64GB+ 主机内存。绑在 llama.cpp 生态上，已有 GGUF 工作流可直接迁移。

## 核心线索
- GitHub：https://github.com/V3sr/chonk.cpp
- 来源：https://news.ycombinator.com/item?id=50905886
- 发布时间：2026-12-21
