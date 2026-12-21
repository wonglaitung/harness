# Content Mappers（TypeScript 7.1）— Compiler-Input-as-Plugin-Contract

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | 十年来「codegen watcher / wrapper compiler / TS DSL」三条绕路的统一替代：`tsconfig.json` 里注册 `contentMappers`，**外部可执行文件经 JSON-RPC over stdio 返回虚拟 TS 模块**（microsoft/typescript-go#4712） |
| 采用广度 | ☆☆☆/5 | 微软第一方内置 TS 7.1；Vue/Svelte 生态此前必须维护 `vue-tsc`/`svelte-check`/Volar，现由 stock tsc + 内置 language server 承担（迁移待观察） |
| 时间新鲜 | ☆☆☆☆☆/5 | TypeScript 7.1，2026-12，首发 <1 月 |
| 社区热度 | ☆☆☆☆/5 | HN **540 points**（Colin Hacks 长文） |
| **总体判断** | ✅ | **新范式（编译器输入格式的插件化契约）** |

## 技术定义 (What)

TypeScript 编译器新增的第一方插件系统。在 `tsconfig.json` 写出 `"contentMappers": [{ "package": "reylo" }]`，包自己在 `package.json` 里声明启动命令与默认扩展名，`tsc` 与编辑器遇到该扩展名的 import 时，把文件内容发给 mapper 进程，换回一个**虚拟 TypeScript 模块**。除类型外，mapper 还能返回两样让编辑体验「原生」的东西：

- **Diagnostics**：把 `.sql` 里的错列名、`.csv` 里的坏行按正确行列号回报为标准 `tsc` 错误
- **Span mappings**：把虚拟 TS 的区间还原到原文件位置，让 hover / go-to-definition / rename 在 `.vue`、`.sql` 内部直接可用

安全模型：形如外部代码执行，CLI 需要 `--runExternalCode`，VS Code 侧带门控。

## 行业痛点 (Why)

`tsc` 一生只认识 `.ts/.js/.json`（及其变体），而真实应用塞满 `.vue/.svelte/.astro/.mdx/.sql/.graphql/.toml/.yaml/.env`。生态只能三选一：

1. **Codegen watcher**（graphql-codegen、prisma generate、sqlc）→ 生成文件落盘，带来陈旧输出、merge 冲突、CI drift
2. **Wrapper compiler**（vue-tsc、svelte-check）→ 内存里猴补 `tsc`，而 **TS 7 迁到 Go 后猴补彻底失效**
3. **把一切重写成 TS DSL**（tagged template、query builder、ORM DSL）→ 为了类型检查牺牲格式

## 旧范式 vs 新范式

- **旧做法**：daemon 监听源码 → 生成 `.d.ts` 落盘 → 编译器再去读；或 fork 一份 `tsc`
- **新做法**：编译器在**打开文件的那一刻**向 mapper 进程请求虚拟模块，不落盘、无 watcher、无 wrapper CLI；同一份 parser 同时供类型（mapper）与运行时（bundler 插件 / `--import` loader），**类型与运行时不再漂移**

## 生产力影响 (How)

- 新增一门格式的「类型化成本」从**维护一个语言服务器 + 一个并行 CLI** 降到**写一个 JSON-RPC 小进程**
- 类型检查延迟从「等 watcher 落盘」变成「保存即生效」
- 对 AI 编码 Agent 的直接红利：Agent 大量产出 `.sql/.yaml/.vue` 这类非 TS 工件，此前它们对 `tsc` 是不可见的盲区；现在这些工件进入类型系统，Agent 的写入错误可在编译期被抓住

## 采用成本

写一个 mapper 进程 + 一个 bundler 插件（或 Node loader），需要配 `--runExternalCode` 与 VS Code 门控。存量 Vue/Svelte 项目需等待生态把 wrapper 迁到 mapper。

## 采用案例

- **Reylo**：`.sql` / `.reylo.yaml` → 类型化 client，同一 parser 供 mr type 与 runtime
- **css-modules-content-mapper**：CSS Module 类名的类型化（此前靠 typed-css-modules 落盘）
- **Vue / Svelte 生态**：官方示例已可用 stock tsc 检查 `.vue`，不再需要 Volar 专线

## 风险/局限

- 只覆盖**类型检查**，不产 JS；运行时必须另配 bundler 插件或 `--import` loader
- mapper 是外部进程 → 供应链攻击面扩大（作者本人提示「一个包同时供类型与运行时，所以两者不会漂移」是双刃剑）
- CLI 需显式 `--runExternalCode`，CI 需加参数
- 生态迁移刚起步，wrapper compiler 仍在位

## 核心线索

- 长文：https://colinhacks.com/essays/typescript-content-mappers
- 官方实现：https://github.com/microsoft/typescript-go/pull/4712
- 发布时间：2026-12（TypeScript 7.1）· 当前状态：活跃 / 刚进主线的第一方系统
- 来源：Hacker News 540 points
