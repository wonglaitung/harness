# gvx — Audited-Diff Upstream Tracking（审计差异预算内的免 VM 用户态沙箱）

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | 两个可组合的新提法：①**执行前宿主锁定**（pre-execution host lockdown）——在进入 guest 之前就用 Seatbelt / Restricted Token+Job Object / Landlock+seccomp 把沙箱进程关好，把"隔离"从运行时行为前移为入门前置；②**审计差异预算**（`< 5.0% audited diff` 对上游每周 gVisor 发布）——把"跟进上游"从口号变成可度量的维护契约，明确拒绝硬分叉。 |
| 采用广度 | ☆☆/5 | Go SDK（pkg.gvx）+ CLI 双形态，已被 TurboBench/独立 recipes 层面参考；提供 Android AAR、Sigstore/SLSA 供应链证明；尚无大规模第三方集成证据 |
| 时间新鲜 | ☆☆☆☆/5 | Show HN 首发 2026-12（< 1 月），版本活跃 |
| 社区热度 | ☆☆/5 | Show HN **68 points**（标题强调 macOS/Windows/Android 的非特权容器，属技术硬核帖，讨论门槛高） |
| **总体判断** | ✅ | **新范式（沙箱基建，方向明确、社区待起量）** |

## 技术定义 (What)

`gvx` 让 guest 代码**直接跑在宿主 CPU 上**，由**纯 Go 写的、派生自 gVisor 的用户态内核**应答 Linux 系统调用。与 Docker Desktop / Lima / WSL2 的根本区别：**不启动持久 Linux VM、不装内核驱动、不跑后台 daemon、不需要 root**。

## 行业痛点 (Why)

1. **VM 太重**：Docker Desktop / WSL2 / Lima 在桌面上是一整套常驻 VM + 驱动 + daemon。
2. **gVisor 路线停滞**：靠硬分叉维护兼容性，上游安全补丁与 Linux 兼容性回灌慢，审计成本不可控。
3. **Agent/CI 时代新需求**：需要以"非特权 + 可嵌入 + 无 hypervisor"方式执行不可信 Linux 代码，而现有方案都要求 hypervisor 或 root。

## 旧范式 vs 新范式

- **旧做法**：跑容器 = 跑一台 VM（或依赖 Hypervisor）；用户态内核靠硬分叉，兼容性与补丁长期滞后。
- **新做法**：进程内用户态内核 + 执行前宿主锁定 + **每周同步上游、审计差异 < 5%** 的可量化维护契约。无 VM、无驱动、无 daemon、无 root。

## 生产力影响 (How)

- **桌面开发**：macOS/Windows/Linux 上直接跑 `docker:dind` 与本地 `k3s`，无需 Docker Desktop / WSL2 / root。
- **CI 降本**：`--backend=systrap` 让无 hypervisor 的 runner（如 GitHub `windows-11-arm`）也能跑容器。
- **Agent 沙箱**：内嵌 `pkg/gvx`（CGO_ENABLED=0、root module 零 C 依赖），在 Go 服务进程内执行不可信 Linux 代码。
- **移动端**：`gvx-android.aar` + 前台服务，在 Android 应用内起 Linux 工具链。
- **GPU 场景**：Apple Silicon 上以 `-gpu=venus` / `-gpu=virgl` 跑无头 Chromium。

## 采用成本

| 项 | 要求 |
|---|---|
| macOS | 仅 Apple Silicon（Intel 不支持）；下载后需 `xattr -d com.apple.quarantine` |
| Windows | Win10 2004+（amd64）或 Win11 24H2 `26100.3915+`（arm64）；需启用 WHP 并重启，`Unblock-File` |
| Linux | 无需 root / 内核模块 / hypervisor 设备；支持 4KiB 与 16KiB 页 |
| 构建 | Go 1.27.4+；`go install`/`go build` 产物需用 `entitlements.plist` 重签名 |
| 供应链 | 9 个归档 + SHA256SUMS + Sigstore attestation + SLSA provenance，可用 `gh attestation verify` 校验 |

## 采用案例

- **`rungvx run alpine:3.20 uname -a`** → `Linux gvx 4.19.0-gvisor ... aarch64`，一条命令验证。
- **docker:dind / k3s**：官方 recipes 覆盖 Docker Engine 与 Kubernetes 无 VM 运行。
- **CI**：`systrap-windows.md` 给出无 hypervisor runner 的通过路径。

## 风险/局限

- **平台边界硬**：Intel Mac 完全不支持（Apple Silicon only）；Windows 版本门槛偏新。
- **用户态内核的固有代价**：系统调用路径比原生内核慢，重 syscall 负载（I/O 密集、大量 fork）需实测。
- **"< 5% diff" 是自我声明的审计口径**，外部难以独立复核；`h`（名字与 sig 相似度）不影响判断但需注意社区体量仍小（68 points），采用广度尚未被验证。
- 与 gVisor 上游强耦合：上游若变更架构，同步成本会上升。

## 核心线索

- GitHub：https://github.com/gfire-sigs/gvx
- 首发来源：Show HN（2026-12），标题 "GVX - Unprivileged Linux Containers via gVisor (macOS, Windows, Android)"
- 发布时间：2026-12（首发 < 1 月）
- 当前状态：活跃（提供 CI badge、SLSA 证明、版本化 BENCHMARKS 与 docs）
- 社区热度：Show HN 68 points（技术硬核，讨论门槛高）
