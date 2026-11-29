# Kernel-as-WASM-Module（真实 Linux 内核编译为单个 wasm 模块：内核不仿真，只仿真用户程序）

## 技术定义 (What)
unkernel 把 Linux 7.x 内核（syscall、调度器、内存管理、ext4、TCP/IP）真正编译成一个 wasm 模块，并带真实 MMU（arch/wasm，Sv48 页表），而不是跑一个模拟器。仿真只发生在用户态：未修改的 aarch64 Linux 二进制（Alpine / Debian 包）被 JIT 编译成 wasm 执行。整页下载约 10MB，内核 70ms 到 /init、0.3s 出 Alpine 提示符，fork+exit+wait 约 60µs（接近原生 70µs，远快于 qemu-system 的 1.2ms）。以零依赖 TypeScript SDK（npm `unkernel`，MIT）发布，同一内核文件可在 Node 与所有主流浏览器运行，可选跑在 Web Worker 里。

## 行业痛点 (Why)
Agent 沙箱长期被三选一锁死：①真 VM 有硬件虚拟化与启动开销（几百 ms~数秒），②容器共享宿主内核因此隔离弱、且仍需服务端，③用户态 Linux 仿真（v86/qemu-wasm）把内核也一起仿真，syscall 慢一个数量级（getppid 1.7µs vs 170ns），fork 慢 20 倍。同时云沙箱意味着每次工具调用都要过网络、要计费、要有凭证，端侧 Agent 拿不到「真 Linux」。

## 旧范式 vs 新范式
- **旧做法**：要跑真 Linux 就得起 VM 或容器 → 必须有服务器 / 宿主 / 虚拟化层。要在浏览器里跑就得接受「整个机器都是仿真的」，于是 syscall、fork、页错误这些最热的路径全落在解释器里，体验注定迟钝。
- **新做法**：内核本身就是可链接进应用的 wasm 模块。真 MMU + 真 ext4 + 真 TCP/IP + 真 cgroups/namespace（足以把 Ubuntu 26.10 起到 multi-user.target），所以程序看到的边界行为与服务器一致；只有用户程序是仿真对象，并且热路径会被 JIT 编译回 wasm（shell 循环 1.6x、sort 2.3x，OpenSSL AES-128-GCM 约 100MB/s）。持久盘落 IndexedDB，页面刷新后改动仍在，坏了自己有 safe mode 回滚。沙箱从「远端资源」变成「应用内依赖」。

## 生产力影响 (How)
对 Agent 基础设施的直接价值有三层：①沙箱延迟从「网络往返 + 冷启动」压到「模块内 boot」，使 per-tool-call 级的隔离变成可负担的默认值，而不只是 per-session；②代码执行能力可以离线、端侧、零密钥地嵌进产品（MIT + 无闭源引擎 + 无 license key），绕过云沙箱的账号/计费/合规链路；③因为内核是真内核，"在沙箱里跑通了但在生产上行为不同" 这类漂移大幅收敛 —— overlayfs、epoll、FUSE、9p、AF_VSOCK、userfaultfd、fanotify 都是同一份代码。

## 采用成本
接入成本极低：npm 装 `unkernel`，一个内核文件同时跑 Node 与浏览器，URL 参数即可调 mem/cpus/jit/data/worker/gl。成本主要在两处边界：①CPU 密集任务显著落后原生（`apk search` 0.8s、`apk add python3` 3.4s），适合 IO/编排/工具调用型 Agent，不适合编译型重负载；②guest 需要 aarch64 用户态，x86 二进制需自行交叉；官方有 Known limits 列表需先核对。

## 核心线索
- GitHub：https://github.com/pithings/unkernel
- 来源：https://unkernel.dev/
- 发布时间：2026-11-29
