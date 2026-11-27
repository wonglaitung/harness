# AutoClip — Stream-End as Ingest Trigger（下播即剪辑触发）+ 剪辑台即 MCP 端点

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆/5 | 新意在**触发时点**与**执行位置**的组合，而非模型能力：接 OBS WebSocket（端口 4455），主播下播后自动无损切片（`-c copy`）并入队；6 类回放源（OBS / Twitch / YouTube / Kick / Discord / 本地录制）；内置 MCP server 让 Agent 反过来驱动剪辑。本质仍是应用层产品（OpusClip 的开源替代） |
| 采用广度 | ☆☆☆/5 | trending 当日 774 stars today、Trendshift 收录、13 语言 UI 与文档、MCP 端已注册（`io.github.zhouxiaoka/autoclip-mcp`）、v1.6 多源回放 |
| 时间新鲜 | ☆☆☆☆/5 | v1.6 为当前版本，Live Replay / Game Highlights 均为近期新增 |
| 社区热度 | ☆☆☆/5 | GitHub trending 高位，有官网/案例页/赞助商体系；讨论集中在「免费替代付费 SaaS」而非范式本身 |
| **总体判断** | ⚠️ | **观察中**：满足「时间新鲜 + 社区共鸣」两点，但概念创新偏弱，属应用层显著改良而非新范式 |

## 技术定义 (What)

本地优先的桌面剪辑器：输入是一个链接、一个本地文件或一路直播回放，输出是可直接发布到 TikTok / Shorts / Reels / 抖音 / 小红书 / B 站的成片（含智能重构图、字幕烧入、封面、标题与发布文案）。关键机制：**把「流结束」当作流水线事件**——OBS WebSocket 触发 → 无损切片 → 自动入队高光检测；同时暴露 MCP server，使任意 Agent 可调用同一套剪辑能力。

## 行业痛点 (Why)

短视频再生产的瓶颈不在"生成"，而在两件与模型无关的事：

1. **素材到手的时间点**：直播结束到第一条切片上线之间的手工窗口，往往决定这波流量是否吃到；
2. **成本与合规**：云端剪辑 = 上传队列 + 订阅费 + 素材出本机。

OpusClip 类产品解决能力，但把素材与订阅留在云端；本地开源工具解决隐私，但没人解决"下播那一刻自动开始"。

## 旧范式 vs 新范式

- **旧做法**：录完 → 手工导入云端 → 排队 → 付费额度 → 下载 → 逐个平台改比例/文案。
- **新做法**：下播事件即入队（OBS WebSocket / Twitch / YouTube / Kick / Discord / 本地录制）→ 本机无损 trim → 本地渲染 → 可全离线（Ollama / LM Studio + Whisper / SenseVoice）→ Agent 通过 MCP 编排发布物料。

## 生产力影响 (How)

- 把"人记得去剪"变成"事件驱动自动排队"，回收的是**注意力与时间窗**，不是算力；
- 一链出片：字幕、封面、标题、平台适配文案由同一次分析产出，避免逐平台重做；
- MCP 端点让剪辑能力进入 Agent 的工具箱（例如周更内容流水线里自动生成切片清单）。

## 采用成本

低（终端用户）：下载桌面应用，自备 API key 或全本地模型；OBS 场景需开 WebSocket 服务端（4455）。对开发者：MCP 接入成本极小，但无云端 API 形态。

## 采用案例

- 主播/长播客作者：OBS 下播后自动产出多条候选切片，人工只做挑选与封面微调；
- 游戏直播（v1.6 Game Highlights）：8s+ 独立高光检测，比整段转录更省视觉/OCR 预算；
- 内容团队：一次长访谈 → 跨平台（横/竖）多版本，无需重复导出。

## 风险/局限

- **应用层天花板**：核心是编排与工程（无损切、自动队列、多平台适配），不构成可被复用的范式原语；
- 本地渲染受机器性能限制，长直播的首次全量分析仍有等待；
- 回放源依赖平台接口（Twitch/Kick 等）稳定性与登录态；
- 「开源 OpusClip 替代」的定位意味着长期会被功能对比衡量，而非概念采纳。

## 核心线索

- GitHub：https://github.com/zhouxiaoka/autoclip
- 官网/文档：https://zhouxiaoka.github.io/autoclip_intro/
- MCP 名：`io.github.zhouxiaoka/autoclip-mcp`
- 首发来源：GitHub Trending（Python, daily，774 stars today）
- 当前状态：活跃（v1.6，MIT）
