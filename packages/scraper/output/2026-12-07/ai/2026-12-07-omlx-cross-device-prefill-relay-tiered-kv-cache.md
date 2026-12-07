# oMLX — Cross-Device Prefill Relay + Tiered KV Durable Cache

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | 提出 **Prefill Accelerator**：把一个长 prompt 的「前若干层 prefill」搬到**另一台机器**上算，而**模型权重、KV cache、decode 全程留在本机**——这不是常见的「拆模型」（tensor/pipeline parallel），而是只把**计算阶段的一小段**外包出去。配套 **Tiered KV Cache（Hot RAM + Cold SSD，safetensors 落盘，重启后仍可复用）** 把 KV 从「会话内缓存」升级为「跨请求、跨重启的持久层」 |
| 采用广度 | ☆☆☆/5 | 一个 Gateway 同时接 OpenClaw / OpenCode / Codex / Hermes Agent / Copilot / Pi / Mistral Vibe / DeepSeek Harness；helper 端可换成跑 NVIDIA 的 Linux 机器（omlx-cuda-helper），形成异构消费级算力池 |
| 时间新鲜 | ☆☆☆☆/5 | 2026-12 进入 GitHub Python daily trending（当日 +306 stars），KV 分层与 Prefill Accelerator 均为当前迭代中的新机制 |
| 社区热度 | ☆☆☆/5 | GitHub trending daily python 第 1 位（306 stars/日）；有独立 DMG / Homebrew tap / 多语言 README（中英韩日意）与 benchmarks 站点 |
| **总体判断** | ✅ | **新范式（ai.infra：推理阶段的跨设备重定位）** |

## 技术定义 (What)

oMLX 是面向 Apple Silicon 的本地 LLM 推理服务器（Apache 2.0），把三件过去分散在不同工具里的事合并成一个菜单栏应用：

1. **分层 KV cache**：热层在 RAM，冷层以 safetensors 写到 SSD；下次命中相同前缀时**从磁盘恢复而不是重算**，且服务重启后仍有效。可选 Affine4 / Affine8（有符号 4-bit / 8-bit）KV 压缩，配 Metal TensorOps decode attention。
2. **Prefill Accelerator（核心新概念）**：长 prompt 的前几层 prefill 交给**配对 Mac**（或跑 omlx-cuda-helper 的 NVIDIA Linux 机器）计算，模型本体、KV cache 与 decode 留在本机。等于把「首 token 延迟」这一项单独拆给第二台设备摊销。
3. **模型驻留策略（Model Residency Policy）**：LRU 驱逐、手动 load/unload、**pin 常驻**、per-model TTL 空闲卸载、进程级内存上限（默认 系统 RAM − 8GB），全部在 admin 面板可视化并即时生效。

另有实验性 multi-Mac 拆分（MLX pipeline ranks + Ring / Thunderbolt RDMA / JACCL、按不等内存做字节感知分片规划）与自定义 Metal kernel（GLM-5.2 的 fused DSA prefill 实测 845 vs ~29 tok/s on M3 Ultra，约 30×）。

## 行业痛点 (Why)

本地推理的现实约束不是「能不能跑」，而是三件事同时不成立：**冷启动重算**（每次新会话把长上下文重算一遍）、**首 token 太慢**（prefill 是长 prompt 的绝对瓶颈）、**内存装不下多模型**。传统解法只有两条：把模型切开（通信成为新瓶颈）或降级模型（能力受损）。oMLX 的思路是：**模型不动，只移动计算阶段，并把 KV 变成可持久化的存储层**。

## 旧范式 vs 新范式

- **旧做法**：KV cache 是进程内、会话内、易失的内存结构，重启即清零；长 prompt 的首 token 延迟由单机 prefill 算力决定；多模型靠手工启停或整体换服务。
- **新做法**：KV 分热/冷两层，冷层落盘并可跨重启复用；prefill 的首几层可以**在另一台机器上预跑**，decode 与模型所有权保持本地；模型驻留由 pin/LRU/TTL 加内存上限策略化托管。

## 生产力影响 (How)

- 让「本地模型 + Claude Code 类工具」真正可用：报告明确说明其 **Claude Code Optimization**——上报模型真实上下文窗口触发 auto-compact（而非按 token 数缩放），并用 SSE keep-alive 防长 prefill 读超时。
- 一台普通 Mac 加一台闲置机器即可摊薄首 token 成本，不需要多卡服务器。
- 冷 KV 落盘让「昨天那段长上下文」第二天仍可续用，省一次完整 prefill。

## 采用成本

- 硬件：macOS 15+ / Apple Silicon（M1–M5）；experimental 分布式需两台机器与 SSH/RDMA 配置。
- 时间：DMG 装上即用（内置自动更新与 CLI shim）；源码装自定义 kernel 需完整 Xcode + Metal toolchain（否则 GLM-5.2 等家族**静默回退**到慢路径，内存占用也更高）。
- 金钱：开源免费；成本即电费与既有硬件。

## 核心线索

- GitHub：https://github.com/jundot/omlx
- 站点：https://omlx.ai · Benchmarks：https://omlx.ai/benchmarks
- Prefill Accelerator 文档：docs/experimental/prefill-accelerator.md
- 首发来源：GitHub Trending（python, daily, 2026-12-07）
- 当前状态：活跃（当日 +306 stars）

## 风险 / 局限

- Prefill Accelerator 与多机拆分均标注 **experimental**，文档含「物理硬件验证清单」，说明尚未广泛验证。
- 跨设备 prefill 的网络/安全边界需自行评估；helper 机器可读到 prompt 前缀内容。
- 自定义 kernel 缺失时是**静默降级**而非报错，容易在不知情下接受 30× 的性能损失。
- 与 vLLM 的 datacenter 级 disaggregated prefill 概念同源，创新在「消费级异构设备」而非机制本身。
