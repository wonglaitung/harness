# Rex (Superlogical) — Agent-Drivable Session Fabric（把终端从「人类屏幕」改成「Agent 可寻址的会话总线」）

## 技术定义 (What)
Rex 是「终端前端 + 多路复用后端」：会话跑在 Rex server 上，断连/崩溃/重启后编辑器、REPL、Agent 原样复活；任意设备接管。关键不在终端本身，而在它把每个 pane 变成可编程对象——`rex run --label tests --split=below` 起命令、`rex wait` 等结束、`rex capture` 读屏幕与回滚缓冲、`rex do` 用 Lua 编排，程序还能通过开放协议主动上报「working / waiting on me / done」三态。

## 行业痛点 (Why)
Agent 与终端交互长期靠「屏幕刮取」：读 ANSI 转义文本猜状态、靠 sleep 等命令结束、靠 tmux 抓屏判断是否卡在权限确认。这是脆弱的字符串启发式，且长任务一断连就前功尽弃。同时人类同时跑十几个 Agent 时无法知道哪个在等自己。

## 旧范式 vs 新范式
- **旧做法**：tmux/screen + 屏幕刮取 + 正则匹配提示符；Agent 用伪终端模拟按键，用超时判断完成。
- **新做法**：会话即服务端实体（可寻址、可恢复、跨设备）+ Pane 即 API 对象（run/wait/capture/type）+ 进程主动声明状态而非被动刮取。终端从「人看的界面」升格为「Agent 与脚本的编排总线」。

## 生产力影响 (How)
Agent 编排脚本无需再 sleep/正则；长时任务（测试、部署、Agent 会话）跨设备续跑；Activity Mode 把进程分组为「工作中/等你/已完成」，解决多 Agent 并行时的人类瓶颈。零遥测、可自托管、免费。

## 采用成本
零成本下载使用（macOS/iOS/iPadOS 客户端 + Linux/Windows/FreeBSD 服务端），无需账号。学习成本主要是替换既有 tmux 肌肉记忆与自写脚本；Windows 客户端仍在 alpha。

## 核心线索
- GitHub：https://www.superlogical.com/rex/download
- 来源：https://www.superlogical.com/updates/rex-available-to-everyone
- 发布时间：2026-12-04
