# Needs-Clause Injection — 服务声明即测试接缝（Capability-Declaration-as-Test-Seam）

## 技术定义 (What)
函数签名里显式列出它所依赖的「服务」（文件系统、时钟、随机源、任务调度器），如 `fn page_size() -> u64 needs { std.sys.Fs }`。编译器在编译期解析服务调用，测试时用 `provide { std.sys.MemFs }` 就地替换实现。依赖注入从框架/容器下沉为类型系统原语。

## 行业痛点 (Why)
测试难以隔离 IO：Rust/Go/Java 需要 mock 框架、接口抽象层或运行期依赖注入容器，测试代码与被测代码之间隔着大量样板。同时「这个函数会不会偷偷写文件」在签名上不可见。

## 旧范式 vs 新范式
- **旧做法**：依赖注入靠 framework（Spring/DI container）、靠 trait 抽象 + mock 库，或者靠沙箱/容器隔离；函数副作用在签名上不可见，只能读实现或跑测试才发现。
- **新做法**：副作用以 `needs` 子句进入函数签名，编译器编译期解析；测试用 `provide` 块替换服务实现，无需 mock、无需容器。副作用从「实现细节」升格为「可被编译器检查的接口契约」。

## 生产力影响 (How)
与内置 property-based testing（自动 shrink）、`verify` 库模型检查、增量 `blood check`（3.6M 行仓库单行改动 ~0.2s）组合，形成「可确定性测试的系统语言」。同类思路（确定性、可注入服务的测试模型）可移植到任何语言的内核设计。

## 采用成本
高：早期 pre-alpha，无向后兼容承诺，自有标准库（UI/SQL/HTTP），生态空白。仅适合做范式参考而非生产采用。

## 核心线索
- GitHub：https://github.com/anomalyco/blood
- 来源：https://github.com/anomalyco/blood
- 发布时间：2026-12-23
