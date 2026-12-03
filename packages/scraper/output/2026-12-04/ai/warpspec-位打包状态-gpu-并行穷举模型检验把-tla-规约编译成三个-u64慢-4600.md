# warpspec — Bit-Packed Spec Compilation + GPU-Parallel Exhaustive Model Checking

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | 把「模型检验慢」归因于**动态类型的值树**而非算法，据此把 TLA+ 规约 + .cfg **编译成定长位打包的 `no_std` Rust 状态机**（PaxosCommit 的整个状态压进 3 个 u64 / 24 字节），再在 GPU 上做 BFS 状态图搜索；同一份生成代码跑 CPU 与 GPU 两条后端，退出码与 TLC 1.8.0 对齐 |
| 采用广度 | ☆/5 | v0.1.0 早期 alpha；仅自证 + 附带 `SKILL.md` 供编码 Agent 调用，无第三方集成 |
| 时间新鲜 | ☆☆☆☆☆/5 | 2026-12 发布（Show HN 同期） |
| 社区热度 | ☆☆☆/5 | Show HN 102 points（未达 150 门槛，但属高信号技术贴）；benchmark 与逐模型对照结果全量开源在 `results/compare/` |
| **总体判断** | ⚠️ | **观察中：概念创新 + 时间新鲜达标；采用广度与更高热度待验证** |

## 技术定义 (What)

warpspec 是一个 TLA+ 显式状态模型检验器。它做了两件传统检验器不做的事：

1. **把动态类型全部消掉。** 作者 profile 出 TLC 慢的真实原因不是搜索算法（BFS 本身很便宜），而是**动态类型**：在任意嵌套的集合/记录/函数/序列上解释 TLA+，76% 时间花在算后继状态、22% 花在哈希与已见集查询。warpspec 的编译器 `tla-gpu-gen` 复用 `tla-mc` 的前端，先用 `TypeOK` 之类的不变量为每个变量推导**定长类型**，然后把一切拍平成位域：有限集合→bitset（每个可能成员一位）、字符串与模型值→枚举、记录与定键函数→拆成独立字段、有界序列→长度 + 固定槽位。PaxosCommit 的 144 种可能消息变成 144-bit bitset，加一条消息是一次按位或，查成员是一次按位与。
2. **同一份生成代码跑两种后端。** CPU 版跑满所有核，GPU 版每个线程取一个前沿状态、算后继、哈希、用 64-bit atomic CAS 插入全局哈希表，新的就检查不变量并压入下一层前沿。两边打印 TLC 格式的反例轨迹。

关键工程细节：作者第一版 GPU kernel 每个 action 分支里都复制哈希+插入+前沿追加逻辑，结果**炸掉了指令缓存**——warp 约 95% 时间卡在取指，32 条线程平均活跃不到 4 条，只比 24 核 CPU 快 3.6×。改成「先算 enabled 动作并打包成 bitmask，再遍历置位」后才有数量级提升。

## 行业痛点 (Why)

- **形式化验证被成本挡在门外。** 一个 PaxosCommit `RM=3` 在 TLC 上要跑 4 小时 40 分。这意味着验证只能在发版前做一次，无法进 CI，无法进 Agent 的迭代回路。
- **「形式化验证」与「Agent 写代码」速度不匹配。** 编码 Agent 现在能一晚生成一套分布式协议实现，但没有同等速度的裁判。验证器比生成器慢 3 个数量级时，验证一定会被跳过。
- **动态解释器的税。** 现有快速方案（tla-mc 编译到 Rust、everystate 零 Java 解释器）仍然保留动态值树，所以单线程仍要 26 秒；位打包后在 CPU 上就是 0.5 秒。

## 旧范式 vs 新范式

- **旧做法**：用解释器在动态值树上做 BFS；把「慢」当作形式化验证的固有代价；验证是发版前的人工关卡。
- **新做法**：静态推导类型 → 位打包成定长状态 → 生成 `no_std` Rust → GPU 上并行穷举。验证从「4 小时 40 分」降到「3.65 秒」，于是它可以进 CI、可以被 Agent 在循环里调用。仓库甚至直接附带 `skills/warpspec/SKILL.md`，`install.sh --skill-dir ~/.claude/skills` 即可装成编码 Agent 的技能。

## 生产力影响 (How)

- **验证频率量级变化**：PaxosCommit 4,600×（4h40m → 3.65s）、LamportMutex 3,856×、EWD998 3,318×。这不是「快一点」，是把「不可用于迭代」变成「可用于迭代」。
- **正确性有第三方基准背书**：warpspec 在 TLC 记录了计数的地方，**distinct states / generated states / search depth 三项完全一致**；191 个 tlaplus/Examples 穷举模型中编译通过 152 个，CPU 上 148 个与 TLC 一致（134 个精确计数+深度，14 个同一被违反的不变量/动作性质），0 个给出错误计数或错误判定，16 条反例轨迹全部匹配 TLC。对照：tla-mc 在同样 191 个上匹配 119 个，IronTLA 匹配 56 个。
- **顺手把「验证即 Agent 技能」做成了分发形态**：验证器不再只是 CLI，而是自带 SKILL.md 的 Agent 能力。

## 采用成本

- 需要 Rust 工具链（1.88+）与 C 编译器；首次编译生成代码要建共享驱动依赖，之后新规约约 2 秒编译。
- GPU 路径需要 NVIDIA GPU + CUDA 12.8+ 驱动 + `cuda-oxide`；大模型首次 GPU 运行要编译 PTX，可能几分钟。
- 尚有明确限制：没有 SANY 前端，每个变量必须能从 `TypeOK` 式 `x \in S` 或 `Init` 推出类型；活性性质/公平性/动作性质只在 CPU 且需状态图全进 RAM；GPU 只检安全性。

## 风险/局限

- **v0.1.0 早期 alpha**：CLI、生成代码、支持的 TLA+ 子集都在变，API 不稳定。
- **不是通用验证器**：位打包的前提是「状态能静态定长表示」，有界性靠人写；无界整数只能保留几位并运行时查溢出（`EWD998Chan` 即因此 fail closed）。
- **规模受显存/RAM 约束**：visited set 与 frontier 必须装进 GPU 显存（或 CPU 的 RAM），这不是符号化方法，是显式状态穷举。
- 与 AI 的关系是**间接但重要**的：它本身不是模型，而是「让 Agent 产出的并发代码可被廉价证伪」的裁判层。若这条链走通，形式化验证会成为 Agent 编码回路的默认环节。

## 核心线索

- GitHub：https://github.com/praveenperera/warpspec
- 技术博客：https://praveenperera.com/blog/tla-model-checking-4600x-faster-on-a-gpu/
- 首发来源：Show HN（102 points）+ 作者博客
- 发布时间：2026-12（v0.1.0 早期 alpha）
- 当前状态：试验中（活跃开发）
