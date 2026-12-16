# AMDA — Zero-ROCm ABI-Shim Runtime

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | 「删掉整个厂商栈」：不是翻译 CUDA 到 HIP，而是**直接实现 CUDA ABI 本身** —— `libcuda.so.1` / `libcudart.so.12|13` / `libcublas.so.12` / `libnccl.so.2` / `libnvidia-ml.so.1` 全部做成 drop-in shim，直连 Linux `/dev/kfd` |
| 采用广度 | ☆☆/5 | 尚无第三方集成证据（首发仅数日） |
| 时间新鲜 | ☆☆☆☆☆/5 | 硬件评测报告日期 `2026-12-15`（gfx942-20261215-m87/m88） |
| 社区热度 | ☆☆☆/5 | Show HN 171 points，进入 HN 首页 |
| **总体判断** | ✅ | **新范式（早期）** |

## 技术定义 (What)

AMDA 是一个 **10.04 MiB、零外部 crate 的 `std`-only Rust GPU 运行时**。它用 2 MiB PDE 隔离的 64 字节 HSA AQL 队列直接对 Linux `/dev/kfd` 下发任务，把 10–25 GB 的 `HIP → CLR → ROCr` 整栈替换成一层 CUDA 12/13.5 兼容 shim。未修改的 CUDA 二进制（含 `llama.cpp`、cuBLAS、cuBLASLt、NCCL）在 AMD CDNA（MI300X/MI325X）与 RDNA2/3/3.5/4（含 128 GB Strix Halo）上**零 `nvcc`、零 LLVM** 运行。

## 行业痛点 (Why)

AMD 生态长期依赖「翻译层」路线：ROCm/HIP 栈体积大、版本碎片化，ZLUDA 等方案需要把 CUDA 转译到另一套 ISA，逐版本追平代价高。结果是：**现有 CUDA 二进制必须重编或重测**，生态迁移的摩擦成本落在每一个用户身上。

## 旧范式 vs 新范式

- **旧做法**：CUDA → HIP 源码移植，或 CUDA → PTX → AMDGPU 的**转译链**（ZLUDA/SCALE/BarraCUDA）。用户需要重编、重测、维护 fork。
- **新做法**：**ABI 即适配层** —— 直接实现 CUDA 驱动/运行时/cuBLAS/NCCL/NVML 的 C ABI，PTX 在本地被解析为 AMDGPU ELF64，Tier 0 纯 Rust 原生 ISA JIT（冷启 54–220 µs，比 LLVM 快 100–468×）。用户侧不改一行代码。

## 生产力影响 (How)

- **「0 ROCm」成为可验证承诺**：同一张 MI300X 上跑 stock ROCm 对照 —— `Qwen2.5-0.5B Q4_0` decode **1,007.3 tok/s（1.28×）**；7B `pp512` 1.19×、decode 1.12×；BF16/FP8 GEMM 与 `hipBLASLt` 持平（1.01× / 0.99×）。
- **规避评测锁定**：显式声明 "no GPU allowlists" —— 不被官方支持列表决定的卡也能跑。
- **双后端差分预言机**（`amda-cli diff`）：把「同一 kernel 在两个后端结果是否一致」变成可自动化检查，这是转译方案普遍缺失的安全网。

## 采用成本

低-中。单 tarball < 20 MiB，`scripts/install_dropin_shims.sh` 装 5 个 drop-in 库即可。风险在学习曲线：WebGPU/裸机之外还需要理解 AQL 队列、HSACO 制品、Tier0/Tier1 JIT 差异。

## 采用案例

- **`llama.cpp`**：未修改的 CUDA 二进制，5/5 压力测试 `dmesg` 零故障，greedy 100% 对齐。
- **8× MI300X xGMI4 集合通信**：`libnccl.so.2` ABI 直接跑 One-Shot/Two-Shot + 3 级树归约，与 tensor-parallel 融合解码图。

## 风险/局限

- **单人/小团队 + pre-1.0**：`amda-core` 功能面极大（自研 PTX parser、cdna3 GEMM 微内核、Stream-K、xGMI4 collective），长期维护性是最大不确定项。
- **Open-Core**：核心 Apache-2.0，企业边界商业；LLVM/Clang 为可选 sidecar。
- **架构上限**：Tier 0 原生 JIT 只覆盖已实现的 PTX 子集（`sm_61`–`sm_90`），复杂 kernel 仍需回退。

## 核心线索

- GitHub：https://github.com/cleett/amda
- 首发来源：Show HN — https://news.ycombinator.com/item?id=... （171 points）
- 发布时间：2026-12 中（硬件报告 2026-12-15）
- 当前状态：活跃（早期，高频迭代）
