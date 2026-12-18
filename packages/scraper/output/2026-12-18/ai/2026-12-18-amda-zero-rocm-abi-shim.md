# AMDA — Zero-ROCm ABI-Shim Runtime

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆☆/5 | 把「厂商 SDK 用户态栈」整体替换为一组 **ABI 级 shim 库**（`libcuda.so.1` / `libcudart.so.12` / `libcublas.so.13` / `libnccl.so.2` / `libcudnn.so.9` / `libnvml.so.1` …），直接对 `/dev/kfd` + 64 字节 HSA AQL 队列发指令。**不装 10–25 GB `/opt/rocm`，不改一行二进制**。配合纯 Rust Tier-0 原生 ISA JIT（冷编译 54–134 µs）与预烘 AQL 单门铃图（~4.8 µs 下发）。 |
| 采用广度 | ☆☆/5 | 社区已验证 RDNA3/3.5（gfx1102/gfx1103/gfx1151）；未修改的 PyTorch 2.16 cu130 / Triton 3.9 / vLLM 0.35 V1 / llama.cpp 可直接跑。第三方项目集成尚未形成。 |
| 时间新鲜 | ☆☆☆☆☆/5 | 2026-12-15～17 集中发布硬件报告 + Show HN，首发 < 1 周。 |
| 社区热度 | ☆☆☆☆/5 | Show HN 200 points。 |
| **总体判断** | ✅ | **新范式（硬件「厂商栈依赖」变为可替换 ABI 表面）** |

## 技术定义 (What)

AMDA 是一个 `std`-only Rust 写的 GPU 运行时与编译器。做法是把 `LD_LIBRARY_PATH` 指向它（或用 `amda-run` 包装命令），于是**未经重编译的 CUDA/cuBLAS/NCCL/NVML 二进制**以为自己在跟 NVIDIA 驱动说话，实际一路落到 Linux 内核的 `/dev/kfd`、HSA AQL 队列和 xGMI/PCIe peer 映射上。核心运行时 **13.86 MiB 压缩包**（`.deb` 仅 **7.21 MiB**），内含 42 个预编译多 SKU AMDGPU HSACO 模块。

## 行业痛点 (Why)

AMD GPU 的替代路径一直被两件事卡住：**（1）** 官方用户态栈 `/opt/rocm` 需要 10–25 GB 装机，且与 CUDA 生态的算子/kernel 库不兼容，任何 PyTorch/Triton/vLLM 项目都要「移植」；**（2）** 即便移植成功，也拿不到 CUDA 生态已优化好的算子库。这导致「用 AMD 卡」在现实里等于「重写一套软件栈」。

## 旧范式 vs 新范式

- **旧做法**：为 AMD 重写/重编译 kernel（HIPify、ROCm 版 PyTorch、`hipBLASLt`、RCCL），装 10–25 GB `/opt/rocm`，性能与算子覆盖取决于移植进度。
- **新做法**：**不移植，只换 ABI 表面**。保留 NVIDIA 二进制与上游 wheel 原样，由 shim 库把 CUDA 调用翻译到 HSA/AMDGCN；`amda cc` 用上游 Clang 直接编译 `.cu` 到 AMDGPU ELF64，绕开 `nvcc`。

## 生产力影响 (How)

1. **零迁移成本**：`pip install` 的上游 wheel、现成 `.cu`/PTX 应用、单机 `llama.cpp` 立刻可用，不必等 ROCm 适配版。
2. **装机体积下降 3 个数量级**（25 GB → 7 MB），CI/容器/边缘节点可行性改变。
3. **性能不靠嘴**：README 给出逐条可比数字——8× MI300X 4 KiB AllReduce 18.97 µs vs ROCm 180.1 µs（7.1–9.5×）；Qwen2.5-0.5B decode 1,007 vs 788 tok/s；27B Q4_0 明确标注 `BIT_EXACT` 与 0.93× 的**退化行**。

## 采用成本

- 时间：分钟级——`LD_LIBRARY_PATH` 或 `amda-run` 包装，无重编译。
- 金钱：开源（`cleett/amda`）。
- 学习曲线：低（用法即环境变量）；深入调优需懂 HSA/AMDGCN。
- 风险自担：厂商 ISA 逆向、无 AMD 官方支持。

## 采用案例

- **PyTorch 2.16 (cu130) + Triton 3.9 + vLLM 0.35 V1**：在 AMD DevCloud 的 MI300X 上未修改直接跑通。
- **8× MI300X OAM 裸金属**（Hot Aisle）：10.13 PF/s FP8、8× 27B Q4_0 724.6 tok/s（对比 ROCm 728.4，99.5% decode parity）、`dmesg` 0 故障。
- **社区硬件**：Ryzen AI Max "Strix Halo" `gfx1151`（UD-Q4_K_M、`cargo test` 164 passed）、RDNA3 dGPU `gfx1102`/`gfx1103`。
- **跨代兼容**：`sm_61` 至 `sm_90` 的既有 CUDA 二进制全部列入支持范围。

## 风险/局限

- **法律/政策**：clean-room 逆向 CUDA ABI 与 AMD 厂商 ISA，无厂商背书，随时可能被驱动/固件更新打破。
- **性能非全胜**：README 自陈 Qwen3.8-27B UD-Q4_K_M 仅 0.93×、Qwen4-35B-A3B Q8_0 0.81×/0.85×（低于 ROCm），大 batch / Q8 路径尚未吃平。
- **覆盖面**：`gfx942` 深度验证、RDNA 仅社区验证；无 GPU allowlist 但保守使用应避开新 SKU。
- **生态边界**：只解决「CUDA 二进制上 AMD 卡」，不解决 AMD 自身工具链/调试器（rocgdb、rocprof）体验。

## 核心线索

- GitHub：https://github.com/cleett/amda
- Show HN：https://news.ycombinator.com/item?id=50906217 （200 points）
- 发布时间：2026-12-15（硬件报告 m88/m87）～2026-12-17（m10-1x、Show HN）
- 当前状态：活跃（自有硬件 + 社区验证并行推进）
- 相关范式对照：**ABI-Compatibility-Layer-as-Migration-Strategy**（把迁移问题从「重写」换成「替换接口表面」）
