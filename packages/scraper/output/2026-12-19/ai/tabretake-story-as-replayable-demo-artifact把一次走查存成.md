# TabRetake — Story-as-Replayable-Demo-Artifact（演示走查即版本化制品，UI 改版后重跑即可）

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | 把「README GIF / 竖屏演示」从**一次性录像**改成**可重放的声明式 story**：`story.json` 记录步骤，`tabretake run --config story.json` 在 UI 改版后**重新执行并验证结果**（官方 2048 例：New Game 按钮从说明下方移到右侧，同一条 story 仍能找到它并校验棋盘重置为两块+分数归零） |
| 采用广度 | ☆☆/5 | 已有 4 个开源 app 示例 story（Vikunja / Memos / Daybreak / TodoMVC）、上游 npm 包、Claude Code 插件 + Agent Skill 分发、被阮一峰技术周刊 issue 421 收录 |
| 时间新鲜 | ☆☆☆☆☆/5 | npm `@gnawbit/tabretake@0.7.1`，2026-11/12 活跃；Show HN 于 2026-12 |
| 社区热度 | ☆☆/5 | Show HN **56 分**（早期，勉强过 50 阈值） |
| **总体判断** | ✅ | **新范式（演示资产层）** |

## 技术定义 (What)

TabRetake 把「一次网页操作演示」录成 `story.json`（Playwright 驱动 + FFmpeg 渲染），本地导出 16:9 与 9:16 的 MP4 / GIF / PNG 封面。关键区别：它**不是录屏**，而是**可再执行脚本**——`tabretake run --config demo.json --readme --vertical --out take-2` 会在同一 URL 重新跑完步骤并重新出图；甚至若只改了主题/缩放，可以**不重启 app** 直接重渲染已有录制。附带 Agent Skill，所以 Claude Code / Codex / Cursor 可以直接改写 story 并产出 README 动图。

## 行业痛点 (Why)

README 里的 GIF 是「保质期最短的资产」：任何 UI 改版都会让它说谎（按钮位置、文案、流程顺序）。维护者要么删掉动图，要么手工重录，于是大量项目干脆不放演示。另一侧：给 Agent 一个「把这次流程录下来，改版后要能重跑」的需求，此前没有可用的制品格式。

## 旧范式 vs 新范式
- **旧做法**：手工录屏 / LICEcap → 上传 → UI 一变就过期；演示与功能验证完全脱钩。
- **新做法**：录制即产出 story JSON；story 可重放、可验证断言（board resets to two tiles and a score of zero）、可只重渲染不重跑；演示资产进入版本控制并可被 Agent 编辑。

## 生产力影响 (How)
把「演示文档」的维护成本从「每次改版重录」降到「重跑一条命令」，并且复跑过程顺带做了 UI 冒烟测试。对开源项目（README 动图）与需要竖屏素材的移动端发布（9:16 + 字幕 + 结尾卡）都省周期。因为 story 是 JSON，Agent 可以在你改完代码后自己更新 story 并重新出图。

## 采用成本
- Node.js 22/24 + Chrome/Edge；`npm i -g @gnawbit/tabretake@0.7.1`。
- 本地录制与渲染（Win/macOS/Linux），无云端依赖。
- 改版后需更新指向已改名控件的步骤（文档明说这是必须人工确认的一步）。

## 采用案例
- 官方示例：Vikunja（移动任务到 Doing）、Memos（写/存/找 memo）、Daybreak（Ray.so 风格化日出图标）、2048（改版后 retake 对照）。
- 分发渠道：Awesome Agent Skills、Claude Code Marketplace。

## 风险/局限
- 早期小项目（56 分 HN），单一维护者。
- 断言能力有限（主要靠「找得到控件 + 结果校验」），不是完整 E2E 测试框架的替代。
- Chrome/Edge 依赖；录制的是本地 demo 数据，需注意泄漏私有内容（官方也提示先检查 GIF）。

## 核心线索
- GitHub：https://github.com/gnawbit/tabretake
- 官网/示例：https://gnawbit.github.io/tabretake/
- npm：https://www.npmjs.com/package/@gnawbit/tabretake
- 首发来源：Show HN（56 points，2026-12）
- 当前状态：活跃（v0.7.1，MIT）
