# Zero C# — 运行时抽取式 C#

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | 把「语言」与「运行时」彻底解耦：C# 15 全类型系统保留，GC/异常/反射/async 全删，arena 成为内存一等概念 |
| 采用广度 | ☆☆/5 | 构建在 bflat（2023 起）与 NativeAOT-LLVM 之上，尚无独立项目集成 |
| 时间新鲜 | ☆☆☆☆/5 | Show HN 2026-11-21 |
| 社区热度 | ☆☆/5 | Show HN 130 分 |
| **总体判断** | ✅ | **新范式（方向性：Runtime-Extraction）** |

## 技术定义 (What)

一个 bflat 分支，把 C# 直接编译成小型原生程序：目标机上不需要 .NET runtime、不需要 GC、不需要安装任何东西。保留的是语言层（C# 15 unions、extension members、新内存安全规则；真泛型每类型一份特化 + static abstract members；默认接口方法、`is`/`as`；records/tuples/匿名类型；lambda 与 `Where/Select/GroupBy`），删掉的是运行时层（GC、异常捕获、反射、async、类型名字）。

同一份不修改的 hello-world，五目标同测同一套用例：

| 目标 | 产物 |
|------|------|
| Linux x64/arm64 | 39,848 B（仅依赖 libc） |
| macOS Apple Silicon | 64,728 B（Mac 自带 clang 链接） |
| Windows x64 | 10,752 B（.exe，Wine 下测过） |
| WebAssembly (WASI) | 15,833 B（wasmtime 运行） |
| DOS / 386 | PROGRAM.EXE 16,384 B（HX DOS extender，Bochs i386 模型） |

## 行业痛点 (Why)

- 语言的吸引力被运行时绑架：想用 C# 就得带上 runtime + GC，于是被排除在嵌入式、复古硬件、无 OS、冷启动敏感的边缘场景之外。
- 反过来，我们也从未量化过"运行时到底为语言贡献了多少" —— 少了 GC/异常/反射，语言还剩多少表达力？
- 现代托管语言的默认假设（内存无限、分配随意、临时字符串满地）在小目标上直接破产。

## 旧范式 vs 新范式

- **旧做法**：语言 = 编译器 + 运行时包。部署带 runtime，内存生命周期由 GC 隐式管理，错误靠 throw，动态能力靠反射，字符串随手分配。
- **新做法**：语言 = 编译期契约，runtime 变成可选件。内存以 arena 为一等概念（一个 arena 一个生命周期，整体释放）；错误用 union 返回值表达；字符串零临时分配 —— `Out.Line($"...")` 直写输出缓冲，`In.ReadLine(buffer)` 读进 span，需长存的字符串才进 arena。

## 生产力影响 (How)

- 给 C# 开出新的部署面：嵌入式、复古硬件、WASM 插件、无 OS 环境，且保留现代类型系统与泛型特化。
- 把"运行时价值"变成可测量的消融实验：同一份源码在有无 GC/异常/反射下的可用性对比。
- 11KB～65KB 的产物规模，对冷启动与分发体积敏感的 CLI/边缘工具是直接的工程收益。

## 采用成本

- 心智：放弃 throw（改成 union 错误）与"随手 new 不管释放"的习惯；反射/async 缺席需重构设计。
- 生态：只能用自建的小型 strings/collections/IO 层，BCL 与 LINQ 不全；要接受 bflat / NativeAOT-LLVM 构建链。
- 金钱：零；工程投入主要在迁移期。

## 采用案例

- 教程自建的问答程序（quiz）：`stackalloc char[32]` 栈缓冲读入答案，错误答案存进 arena 直到结束 —— 一份源码走通输出/输入/坏输入/arena 四个教学环节。
- 五目标同源验收：作者要求同一套测试在所有目标上产出完全相同的输出，把跨平台一致性做成了硬约束。

## 风险 / 局限

- 单点 fork 维护：上游 bflat / C# 15 特性会持续漂移。
- 放弃异常与反射后，与 .NET 生态的库兼容性基本断裂。
- "无 GC" 的真实代价是必须显式设计 arena 生命周期 —— 对长驻服务类负载，这一模式的收益与风险都尚未被大规模验证。

## 核心线索

- 站点/首页：https://onurgumus.github.io/zero-csharp/index.html
- 教程：https://onurgumus.github.io/zero-csharp/tutorial/index.html
- 首发来源：Hacker News Show HN（130 points，2026-11-21）
- 当前状态：可用（含教程 + how-to + 完整库 reference）

## 为什么判定为新范式

满足 2 个硬维度：
- **概念创新**：把"C# 是托管语言"这一默认属性当作可拆解项移除，并提出 arena-as-lifetime 的内存范式替代 GC；同时用"纯运行时删除"的方式反向测量语言价值。
- **时间新鲜**：Show HN 首发当周。

社区共鸣（130 分）与采用广度（0）尚弱，故标注为"方向性新范式"，观察是否被嵌入式/WASM 项目采用。
