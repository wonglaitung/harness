# zerolang (Vercel Labs) — Intent-as-Source, Machine-Code-as-Target

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆☆/5 | 明确反转了"源码→编译→二进制"的因果方向：纯英文 `intent.md` 是输入，运行中的二进制是输出；**没有编译器、没有 build step**，Agent 直接产出 hex 字节，`zero` 用两个独立 in-process 解码器 + fail-closed 静态验证器在运行前裁决 |
| 采用广度 | ☆☆/5 | 由 Vercel Labs 官方发布（Active Experiments），带独立官网 zerolang.ai + 跨平台预编译二进制 + npm/CLI 分发；尚无第三方引用证据 |
| 时间新鲜 | ☆☆☆☆/5 | 2026-12-23 首次出现在 GitHub Trending（TypeScript daily），VERCEL LABS EXPERIMENT 徽标，属新品 |
| 社区热度 | ☆☆/5 | 当日 16 stars（早期绝对值低，但由 Vercel Labs 组织号发布 + 官网/文档配套，通常会在数日内爆发） |
| **总体判断** | ✅ | **新范式（早期，需 2-4 周二次验证）** |

## 技术定义 (What)

传统链路是 `人写源码 → 编译器/链接器 → 机器码`。zerolang 把编译器这一环**整个删掉**：

1. 项目输入是自然语言制品：`intent.md` + 可选 schema + `tests/public.json` + 可选 `spec.json`
2. 编码 Agent 直接写出 x86-64 / AArch64 / WebAssembly 的**机器码 hex 字节**
3. 另一个 Agent 对着 `intent.md` 审计这些字节
4. `zero verify` 用**两个独立的进程内解码器** + **fail-closed 静态验证器**在运行前拒绝任何未经证明的二进制
5. `zero receipt` 产出可核对的收据；`zero run-leaf / trace-leaf / fuzz / profile` 做行为验证

关键设计：内置 AArch64 模拟器 + WebAssembly 解释器，使"验证与运行"在任意宿主平台上都不依赖目标硬件。

## 行业痛点 (Why)

- **编译器是人与机器之间的中间层，但它同时是抽象泄漏的来源**：你需要信任编译器做对了，也需要为它的语法、类型系统、构建系统付出学习成本。
- Agent 时代出现了一个反向张力：模型已经能写机器码，但**没有工具能给"模型手写的机器码"背书**。审查人会问："这串字节凭什么可以运行？"
- 现有链路里，`intent → 行为`的语义保真度在编译这一步断了：没人能证明编译产物符合原始意图。

## 旧范式 vs 新范式

- **旧做法**：人类可读源码 → 编译器 → 目标码 → 人工 review（review 对象是源码）
- **新做法**：人类 `intent.md` → Agent 写 hex 字节 → 双解码器 + 静态验证器门禁 → 人类**判断运行中的程序**（review 对象是行为 + 收据）

"人拥有输入的设计，人判断输出的运行程序" —— 中间那段从"信任编译器"变成"信任验证器"。

## 生产力影响 (How)

- 把 Agent 的能力从"生成源码"上移到"生成可直接运行的制品"，省掉整条构建流水线
- 验证器的存在让"Agent 手写机器码"从不可审计变成**可门禁、可存证**（receipt）
- 对安全研究/CTF/嵌入式/无编译器环境有直接价值：`zero fuzz --target linux-aarch64` 可在任意宿主机上模糊测试 ARM64 leaf
- 对熟悉 x86-64/AArch64 编码与逆向的人，学习曲线显著短于其护城河的高度——这不是"给所有人用的新语言"，而是"给 Agent 用的新后端"

## 采用成本

- 时间：低门槛试用（`curl | sh` 或 `npx`），但要产出靠得住的 leaf 需要懂机器码语义
- 学习曲线：高（hex 字节是字面目标，人类几乎不直接手写）
- 生态：实验性（Vercel Labs Experiments），API 可能变更

## 采用案例

- Vercel Labs 自用实验（"Write the intent in plain English, and let agents write the machine code"）
- 尚无第三方采用案例

## 风险/局限

- **验证器 = 新的信任根**：fail-closed 静态验证器自身的正确性就是全部安全性所在（可对照 "False Computer-Checked Proofs" 那条情报：单一实现的验证器不构成证明）
- 双解码器（含 Zydis 差分测试）已是对此风险的显式防守，但覆盖面受测试语料限制
- 实验阶段；无外部 star 背书；无 benchmark 公开
- 对高层语义（分配器、异常、GC）无抽象——只适合 leaf/自包含目标

## 核心线索

- GitHub：https://github.com/vercel-labs/zerolang
- 官网/文档：https://zerolang.ai/
- 首发来源：GitHub Trending TypeScript daily（2026-12-23），Vercel Labs 官方实验
- 发布时间：2026-12 月（trending 时点为 12-23）
- 当前状态：活跃 / 实验性
