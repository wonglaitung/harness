# auto-rockbox（arb）— 技能复利式净室移植

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆☆/5 | 把「Agent 逆向移植固件」拆成两层可复用资产：(1) 硬件在环的 dev loop + 测试台（`arb` CLI），(2) 纯 Markdown 的 `skills/` 方法论目录（bring-up / clean-room / adding-a-target / testing / audio-quality / battery / release）。第一次移植的**方法**被蒸馏成技能包，第二次移植只用了 4 小时 |
| 采用广度 | ☆☆/5 | 新项目，已有 2 个真实目标（YP3 = SL6801 双 Cortex-M4，TS17 = Actions Lark Cortex-M4F）跑通并发布；无第三方引用 |
| 时间新鲜 | ☆☆☆☆☆/5 | 2026-11-14 首次公开（HN 275 points 原帖） |
| 社区热度 | ☆☆☆☆/5 | HN 275 points + Show/项目站 rockslop.jayd.ml；GitHub 提供可复用 toolkit（jaydens-tasty-slop/auto-rockbox） |
| **总体判断** | ✅ | **新范式（Agent 工程方法论）** |

## 技术定义 (What)
`arb` 是一个面向「把 Rockbox 移植到无名廉价 MP3 播放器」的开发闭环与测试台：它刷入构建、按脚本发送按键序列、等待设备自行回到 PC、回读日志/帧缓冲/摄像头拍摄的屏幕画面；在此之上跑长时间 soak/torture、Line-In 音频质量比对、电池与蓝牙距离测试，并管理 SD 卡。每个播放器只是一个 `Target` 类，其余全部共享。

## 行业痛点 (Why)
逆向一个无文档嵌入式平台（无 SoC 资料、无 flash dump、仅有 boot ROM 的 USB 恢复模式）历来是最难、最耗人的工作之一，通常需要焊接、逻辑分析仪与数月试错。而 LLM 擅长生成代码，却**不擅长在没有测量回路的情况下收敛**——缺的从来不是生成能力，而是可重复的验证闭环。

## 旧范式 vs 新范式
- **旧做法**：靠人肉反复刷机、试错、读串口；逆向知识留在个人脑子里；每换一个设备几乎从零开始。
- **新做法**：先造测量回路（刷写 + 按键脚本 + 帧缓冲抓取 + 音频/电池/蓝牙测量），再让 Agent 在这个回路里试错；把「这次怎么成功的」写成 `skills/*.md`，下一次移植由 Agent 加载这些技能自行复用。关键约束被写进 `clean-room.md`：**drivers 必须保持净室（clean）**，来自固件研究的只有寄存器事实、初始化值与数据表。

## 生产力影响 (How)
- 首例 YP3：512 KiB SRAM（此前 Rockbox 最小目标为 2 MiB）、2 MiB NOR、192 MHz、无 cache 的 XIP——移植后「能启动、能放音」，约一周 boot，调优再一个月；作者自述「我基本没参与」；
- 第二例 TS17：**4 小时**从零到跑起 Rockbox；
- 复利效应明确：第一个 port 的产出不是「一个固件」，而是「一套让下一个 port 变便宜的工具 + 技能」。

## 采用成本
- 时间：单个目标从「一周起步 + 一月调优」降到「数小时」（在有技能包的前提下）；
- 金钱：目标硬件 $9–$20；主要成本是 token/订阅；
- 学习曲线：中——需要能读懂 boot ROM 恢复模式、USB 载荷、帧缓冲格式；但方法论已被写成 checklist（`arb checklist init/check PLAYER`），并随 MR 强制携带。

## 采用案例
- YP3（SL6801）：经 boot ROM USB 恢复模式（smartlink_flash 的 `smtlink_dump`）+ 小服务载荷；
- TS17（Actions Lark）：经 boot ROM ADFU 下载模式（pyusb）+ 片上 gadget；
- 代价清单被诚实记录：失去插件与放音并发（共享 128 KiB arena）、无 voice、仅英文、无 dircache、播放列表上限 400 等。

## 风险/局限
- 面向极低资源目标（512 KiB SRAM）时只能做「残血构建」，功能裁剪剧烈；
- 仓库自身标注 README 由 LLM 生成（COGNITION HAZARD WARNING），需以代码与 checklist 为准；
- 净室边界依赖纪律：什么算「寄存器事实」、什么算「衍生实现」是灰区，法律风险需自行评估；
- 生态窄：先发条件苛刻——要有可用的 ROM 恢复模式，否则仍需焊接。

## 核心线索
- 项目站：https://rockslop.jayd.ml
- 工具包：https://github.com/jaydens-tasty-slop/auto-rockbox
- 首帖：https://jayd.ml/2026/11/14/rockbox-on-yp3.html （HN 275 points）
- 发布时间：2026-11-14
- 当前状态：活跃（已有第二个 port，作者称第三个即将发布）
