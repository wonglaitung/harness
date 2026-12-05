# Weavon — Parity-Budget Port

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | 把"兼容性"从形容词变成有分母的可复算比率（65,891/65,937），并公开 46 条缺口；同时提供 alias 级 drop-in 安装，让迁移决策可审计 |
| 采用广度 | ☆☆/5 | v0.2.0 新发布；已有 Homebrew tap、Scoop bucket、GitHub Action、容器镜像四条分发通道 |
| 时间新鲜 | ☆☆☆☆☆/5 | v0.2.0 为当前版本，处于首发期 |
| 社区热度 | ☆☆☆☆/5 | Show HN 234 points，同时进入 HN 首页；HN Jobs 274 分级别的高分池 |
| **总体判断** | ✅ | **新范式** |

## 技术定义 (What)

Weavon 是 Pandoc 3.13 的 Rust 重写，9.26 MB 单二进制。它不宣称"完全兼容"，而是公布一个可复算的比率：

**65,891 / 65,937 = 99.93%** 的 Pandoc 自带测试单元命中率，剩下 46 个逐条写进 `differences-from-pandoc` 文档。

`--as-pandoc` 模式把 `pandoc` 做成指向 `weavon` 的软链，现有脚本、Quarto、Make 全部零改动运行。

v0.2.0 新增：内置 Rust PDF 引擎（`--pdf-engine=embedded`，无 TeX 渲染文字/数学/SVG，嵌入字体子集并写 PDF 标签）；`--filter FILE.wasm` 沙箱化 WASM 过滤器；PyO3 / Node-API 绑定；`weavon mcp` 把文档转换暴露成 MCP 工具；`weavon extract` / `weavon redact`。

## 行业痛点 (Why)

重写成熟工具的最大阻力从来不是"能不能做出来"，而是"用户敢不敢切"。

Pandoc 是文档转换事实标准，但它是 Haskell 写的、要拖数 GB 的 TeX 才能出 PDF。CI 镜像因此臃肿。想用 Rust/Go 做替代品的人很多，但每个都面临同一个质问：**你和 Pandoc 到底差多少？**

过去这个问题的答案是"看文档吧"，于是迁移评估变成数周的踩坑试错。

## 旧范式 vs 新范式

| | 旧做法 | 新做法 |
|---|---|---|
| 兼容性表述 | "兼容 Pandoc 大部分功能" | 99.93%，分子分母全公开 |
| 缺口 | 未知，靠用户发现 | 46 条明示清单，可逐条核对 |
| 迁移方式 | 手改脚本、逐步替换 | `--as-pandoc` 一条软链，零改动 |
| 回滚 | 重装原版 | `weavon setup --unlink`，且只删指向自己的链 |
| PDF 依赖 | 数 GB TeX | 内置 Rust 引擎，容器无 TeX |
| 验收者 | 作者 | 用户（读缺口清单判断自己踩不踩得到） |

## 生产力影响 (How)

- **CI 瘦身**：容器镜像不需要 TeX，也不需要 shell，构建层数和拉取时间同步下降
- **迁移决策成本坍缩**：从"花两周试"变成"读 46 行看自己用不用那 46 个特性"，一次阅读即可下结论
- **可逆**：默认不覆盖已有 pandoc，`--unlink` 精确回滚，试错成本接近零
- **Agent 可达**：`weavon mcp` 让文档转换成为 Agent 工具；`weavon extract` 输出文本/分块直接供 RAG 使用

## 采用成本

- 安装：一条 curl / brew / scoop / cargo b install / docker run
- 切换：加 `--as-pandoc`，或 `weavon setup --as-pandoc`
- CI：`uses: weavon/weavon@v0.2.0` + `as-pandoc: true`
- 学习曲线：≈0（命令与 pandoc 一致）
- 真实成本：核对那 46 条缺口是否命中你的用法

## 风险/局限

- 99.93% 的分母是 Pandoc 自带测试单元，不等于"覆盖所有真实世界的畸形输入"
- 生态差距：Pandoc 十余年的 Lua filter 生态、第三方模板不是测试语料能覆盖的
- v0.2.0 尚早期，长期维护承诺未验证
- `--as-pandoc` 软链模式对依赖 pandoc 版本号探测的脚本可能产生意外行为
- 不是 AI 能力，价值在于"给 Agent 提供可靠的文档 I/O 底座"

## 核心线索

- GitHub：https://github.com/weavon/weavon
- 首发来源：Show HN（234 points）+ HN 首页
- 发布时间：v0.2.0，2026-12
- 当前状态：活跃，早期
- 兼容性看板：https://weavon.org/dashboard.html
- 基准页：https://weavon.org/benchmarks.html
