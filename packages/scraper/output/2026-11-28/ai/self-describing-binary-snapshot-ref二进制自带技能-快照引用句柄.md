# Self-Describing Binary + Snapshot-Ref（二进制自带技能 + 快照引用句柄）

## 技术定义 (What)
Vercel Labs 的 agent-browser 是一个原生 Rust CLI，把浏览器自动化从「Agent 框架里的一个库」降级为「Agent 每次调用一条 shell 命令」。核心机制有二：(1) snapshot 把页面渲染成紧凑的可访问性树文本，每个元素带一个稳定引用 @e1/@e2，Agent 只对 ref 操作，不看 HTML/CSS；(2) 浏览器驻留在常驻守护进程里，命令之间保持打开，因此每一步都是短 shell 调用。更具范式意义的是它的技能分发方式：CLI 二进制**自带**与自己版本匹配的 agent skill，Agent 运行 `agent-browser skills get core` 现场取用，安装到 harness 里的只是一个薄 stub，指向「去问已安装的 CLI」。同一模式当天在 Omnigraph 独立出现（`omnigraph skill export ~/.claude/skills/omnigraph`），构成「二进制即文档真源」。备选名：Binary-Carries-Its-Own-Skill。

## 行业痛点 (Why)
Agent 工具链的根本矛盾：技能文档（Markdown skill / AGENTS.md / MCP schema）是静态快照，工具是会升级的二进制，两者必然漂移。版本一升级，Agent 就按过期指令调用已改签名的命令，产生「声明-实现背离」类失败。另一方面，浏览器自动化把页面塞给模型时，HTML 冗长且选择器脆弱，每次 DOM 变动都要重新推断。

## 旧范式 vs 新范式
- **旧做法**：工具文档写在 README 或独立 skill 仓库里，靠人工同步版本；Agent 面对原始 DOM/HTML 或写易碎的 CSS/XPath 选择器；浏览器由 SDK 在进程内管理，Agent 必须写代码才能操作。
- **新做法**：技能作为构建产物打进二进制，运行时按已安装版本导出，harness 里只放取用入口 —— 文档无法超前或落后于实现。页面被压缩成带稳定引用的可访问性树，Agent 以 ref 为句柄操作，点击命中率由 CLI 保证（目标隐藏/禁用/被遮挡时显式失败而非报成功）。浏览器是常驻服务，Agent 侧完全无状态。

## 生产力影响 (How)
Agent 侧无需理解 DOM、无需维护选择器、无需长驻进程；每次交互是一条可重试的短命令，天然适配 shell 型 harness（Claude Code / Codex / Cursor）。技能随 CLI 版本自动对齐，消除升级导致的指令漂移，这是当前 Agent 工具链最频繁的静默故障源之一。

## 采用成本
极低：`npm i -g agent-browser && agent-browser install`，无需账号；支持 --cdp 附加已有 Chrome、可切换 Lightpanda/Obscura 引擎、可接 Browserbase/Kernel 等云浏览器。学习成本约半小时（open → snapshot -i → click @e1 → get url 五步循环）。风险：常驻守护进程的空闲关闭与状态持久化需配置，长会话需注意 ref 失效——导航或 DOM 变更后必须重新 snapshot。

## 核心线索
- GitHub：https://github.com/vercel-labs/agent-browser
- 来源：https://github.com/trending/rust?since=daily
- 发布时间：2026-11-28
