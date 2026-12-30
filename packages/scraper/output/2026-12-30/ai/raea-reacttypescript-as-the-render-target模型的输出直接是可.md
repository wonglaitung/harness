# raea — Render Anything Engine（React/TS 作为渲染目标）

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | 选择**「AI 已经会写的那种代码」**（React + TypeScript）作为渲染中间表示，用 Rust + Bevy 自研引擎在本地 GPU 上出视频/3D/游戏。命名了新提法：**Render Anything Engine (for Anyone)**——模型不输出 prompt/SVG/DSL，而输出可直接执行的组件树。同时把**技能安装到 `~/.claude/skills`** 作为产品入口（`curl -fsSL https://raea.io/install \| sh` 顺带教会 Claude Code 怎么写/渲染/检查 raea 作品） |
| 采用广度 | ☆/5 | 单一公司（shinyobjectz），尚无第三方集成；发布极频繁（0.1.3 → 0.1.6 数周内） |
| 时间新鲜 | ☆☆☆☆☆/5 | 首次进入 GitHub Trending 为 2026-12-30，当日 +295 stars；版本 0.1.x 迭代中，极新 |
| 社区热度 | ☆☆☆/5 | GitHub Trending TS 当日上榜 +295 stars；生态侧被 Trendshift/HelloGitHub 收录条目级别（相对早期项目达标） |
| **总体判断** | ✅ | **新范式**（概念创新 + 时间新鲜 + 社区共鸣） |

## 技术定义 (What)
一个桌面应用 + 自研引擎：你告诉 AI「做什么」，你自己的 AI（Claude / ChatGPT / Kimi / 本地模型）**写 React + TypeScript**，引擎在**你自己机器的 GPU** 上渲染成视频、动态图形、3D 场景和游戏。产物进入项目 feed，你可以在里面查看、拖时间轴、在 3D 场景里走动打点评论，再回传给 agent。引擎与 app 免费，Pro 收云存储/发布。

## 行业痛点 (Why)
- AI 生成视频目前是「模型出像素」路线：不可编辑、不可复算、不可手改。
- 或者走「agent 生成 Remotion/Motion Canvas 代码」，但缺乏配套的**本地渲染器 + 评审回环**，agent 看不到自己出了什么。
- 人类想要的是 CapCut 式的可手编时间轴（trim/split/速度曲线/冻结帧），而不是抽卡。

## 旧范式 vs 新范式
- **旧做法**：视频生成模型出像素（不可编辑）或云端 SaaS 出片（数据外卖、订阅锁定）；agent 单向输出，没有本地渲染与回看。
- **新做法**：**React/TS 就是渲染目标**——模型的输出天然可 diff、可手改、可被 agent 重新渲染检查；渲染在**本地 GPU**完成；评审界面里的每一条批注都变成 agent 的下一轮输入（Review 标签页 → 每条评论直达 agent）。

## 生产力影响 (How)
已在 0.1.x 内落地的具体能力：
- **0.1.4 时间轴**：手动 trim / split / move、速度曲线、冻结帧与关键帧，在每条 film/sound/scene 之下（"the way CapCut works"）。
- **0.1.3 场景**：agent 发出 3D 场景，你走进去、在图内钉评论、手动移动部件——**每次改动都写回该场景自己的代码**。
- **0.1.5 Index**：本机文件夹/磁盘/Apple Photos 按内容检索，M5 Pro 上 10,000 张图片 <1 分钟。
- **0.1.5 `/goal`**：让 agent 持续跑到你设定的条件成立为止。
- **0.1.6 Lighter**：空闲时归还内存，静置 CPU 降 34%。
- **安装即技能分发**：installer 把 raea skill 放进 `~/.claude/skills`，Claude Code 立刻会写/渲染/自检 raea 作品 —— 「agent 能力通过安装器交付」。

## 采用成本
- macOS Apple Silicon / Linux x86_64 / Windows x86_64；`curl -fsSL https://raea.io/install | sh` 一条命令。
- 引擎与 app 免费、无需账号；Pro/Team 为付费增量（云存储、跨机搜索、发布、5 人席位）。
- 授权 FSL-1.1-ALv2（非 OSI 开源，源码可得但有限制）。
- 作者自述不稳：**Linux 与 Windows 上尤其糙**；"raea releases experimentally and often"。

## 采用案例
- **"Made in raea" 作品集**（raea.io/made）与 5:50 官方教程（`media.raea.io/#goose-learns-raea`）。
- **bug 上报走 agent**：`raea bug` 让 agent 直接替你开 issue —— 反馈通道本身 agent 化。
- 生态里与 **HyperFrames（HeyGen, HTML→MP4, +722 stars）** 同轨，两者共同验证「代码即视频渲染中间层」这条赛道。

## 风险/局限
- 早期不稳定，跨平台质量不均。
- 视频/3D 渲染吃本地 GPU；长片渲染排队仍是现实约束。
- FSL 许可对未来商业化有限制，不是完全开放。
- 「模型写 React+TS」依赖模型能力；模型对 3D/Bevy 语义不熟时错误率上升。
- 与 HyperFrames/CompressO 等同一批 trending 项目构成竞争。

## 核心线索
- GitHub: https://github.com/shinyobjectz/raea
- 官网: https://raea.io · 说明: https://raea.io/why/ · 文档: https://raea.io/learn/
- 首发来源: https://github.com/trending/typescript?since=daily (2026-12-30, +295 stars today)
- 发布时间: 2026-12（0.1.3–0.1.6 近数周内连续发布）
- 状态: 活跃 / 实验性发布

## 为什么这是新范式
1. **概念创新**：把渲染中间表示选成「模型最擅长的代码」（React+TS），并且**评审回环也在同一引擎里**（画面 → 批注 → agent 改代码 → 重渲），而不是模型出像素后人类只能在像素上抓狂。
2. **时间新鲜**：首发/上榜 <1 周。
3. **社区共鸣**：GitHub Trending 当日 +295 stars。
4. 附带一个值得记录的分发范式：**安装器 = 技能分发器**（install 时写入 `~/.claude/skills`，agent 立刻具备该工具的使用知识）。
