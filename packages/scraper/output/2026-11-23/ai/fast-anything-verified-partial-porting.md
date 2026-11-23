# fast-anything — Verified Partial Porting（记录-回放门控的热点函数局部移植）

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ★★★★☆ | 把「Rust 重写」重构为「以真实调用回放为等价性证据的门控式局部移植」，并提出「移植最外层循环而非内层小函数」的反直觉工程律 |
| 采用广度 | ★★☆☆☆ | 单一作者项目，暂无其他项目引用；但已具备 Claude Code plugin / MCP server / Skill 三种 Agent 接入面 |
| 时间新鲜 | ★★★★☆ | 新发布（Trendshift 上榜，属近数周项目） |
| 社区热度 | ★★★☆☆ | Hacker News 179 分（"Don't rewrite it in Rust. Rewrite the 5% that's slow."） |
| **总体判断** | ✅ | **新范式（性能工程 + Agent 工作流）** |

## 技术定义 (What)

一条命令 `fast-anything go --agent claude -- python app.py`，自动完成：

1. **scan**：剖析应用，按「时间占比 × 可移植性」给函数排序
2. **port**：录制最多 500 次真实调用 → 生成单函数 Rust crate + `TASK.md` → 交给编码 Agent 移植
3. **verify**：release 构建并回放每一条录制调用；额外自动派生边界用例（NaN、±infinity、-0.0、0/±1、非 ASCII、空输入、16× 放大输入、shrunk 随机切片），由原实现给出正确答案作为 oracle
4. **enable / disable**：一段带标记代码块的字节级增删，完全可逆
5. **bench**：交错运行原始版 vs Rust 版

**启用条件（双重门）**：① 所有用例一致（浮点容差 1e-9，原实现报错处新实现也必须报错）；② **单次调用的 Rust 跨界成本必须小于被节省的工作量**——"正确但更慢"的移植不会被启用。

## 行业痛点 (Why)

- 全量 Rust 重写：数月人力、分钟级编译、GB 级 target/，而运行时其实集中在少数函数
- LLM 手写热点：看似正确实则静默偏差（该项目自曝案例：把"按字符比较"写成"按字节比较"，148/500 条真实调用能抓到）
- 缺乏对真实调用分布的等价性证据，只能靠人工 review 兜底

## 旧范式 vs 新范式

- **旧做法**：全应用重写（不可逆、重测成本高）；或信任 LLM 直改热点 + 单元测试
- **新做法**：真实调用录制作为等价性证据 → 自动差分回放 + 派生边界用例 → 双重门控（等价 + 净收益为正）→ 字节级可逆启用

## 生产力影响 (How)

跨语言热点加速从「季度级项目」降为「一条命令 + 数分钟编译」。已复现收益：

| 应用 | 优化前 | 优化后 |
|---|---|---|
| Python 模糊去重（700 名） | 4.91s | **42ms，116×** |
| TypeScript 模糊去重（2000 名） | 3.11s | **155ms，20×** |
| PHP 模糊去重（600 名） | 2.94s | **53ms，55×** |
| Go 模糊去重（3000 名） | 3.02s | **144ms，21×** |
| Ruby 模糊去重（400 名） | 3.13s | **228ms，14×** |
| C# 模糊去重（4000 名） | 4.03s | **312ms，13×** |
| Java 模糊去重（4000 名） | 3.50s | **1.18s，3×**（函数级 11×，其余为 JVM 启动） |
| C mandelbrot | 431ms | **127ms，3.4×** |

**最重要的可迁移洞察**：移植「能覆盖的最外层循环」而非内层小函数。只移植内层 `levenshtein` 时 Python 只有 35×、Go 只有 1.9×——跨界调用次数是决定性变量。

## 采用成本

- 需 Rust 工具链（rustup）+ 目标语言绑定（PyO3 / napi-rs / C ABI 桥接：Ruby Fiddle、Java FFM、cgo、PHP FFI、.NET NativeLibrary、R `base::.C()`）
- 支持 Python 3.10+ / Node 22+·Bun·Deno 2+ / Ruby 3.3+ / Java 22+ / Kotlin JVM / Go 1.22+ / PHP 8.1+（需 FFI）/ C·C++ / C# .NET 8+ / R 4.0+
- **限制**：仅能移植「顶层、确定性、入参为纯数据（数字/字符串/列表/字典）」的函数
- `FAST_ANYTHING_DISABLE=1` 可随时回到原实现

## 采用案例

- **Agent 接入三形态**：Claude Code plugin（`/plugin marketplace add EL4CTEO/fast-anything`）、内置 MCP server（8 个工具：fast_scan/port/verify/enable/disable/bench/report/status）、以及 `skills/fast-anything/SKILL.md` 教任意 Agent 执行该循环
- **PR 产物**：`report` 生成 markdown + SVG 性能卡，可直接贴 PR

## 风险 / 局限

- 等价性只覆盖「录制到的调用分布 + 派生边界用例」，未录制路径仍可能是语义偏差来源
- 仅支持确定性纯数据函数——涉及 I/O、并发、闭包捕获的函数无法移植
- 每语言靠不同 FFI 桥，桥本身的版本/ABI 兼容性是维护负担
- 单作者项目，长期维护性待观察

## 核心线索

- GitHub：https://github.com/EL4CTEO/fast-anything
- 首发来源：Hacker News 179 分 / Trendshift 上榜
- 发布时间：2026-11（近数周）
- 当前状态：活跃

## 为什么判定为新范式

1. **概念创新**：定义了「以真实调用录制为等价性证据的门控式局部移植」，并给出「外层循环优先」的反直觉工程律
2. **时间新鲜**：近数周
3. **社区共鸣**：HN 179 分（超过 150 阈值），进入热门讨论
