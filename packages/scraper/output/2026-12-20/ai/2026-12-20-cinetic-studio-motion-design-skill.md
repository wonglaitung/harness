# Cinetic Studio — Skill-Bundled Review Loop for Motion Design

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | 把「动效设计」从一次性生成改成**可评审回路**：交付物是「电影 + 改它的代码」；技能自带 `tempo.py`（节奏体检）、`fx_preview.py --sheet`（接触表）、`evals/studio.py`（隔离副本自测）、export checks（导出后验收） |
| 采用广度 | ☆☆/5 | 单项目，但以 `npx skills add` / Codex plugin marketplace / Claude Code plugin 三条渠道分发，可被任意 harness 安装 |
| 时间新鲜 | ☆☆☆☆☆/5 | v3.0.0，GitHub daily trending 当日 **1,319 stars today**（2026-12-20） |
| 社区热度 | ☆☆☆☆/5 | 单语言榜日增 1,319 星（本批 trending 最高），且 README 自带 60 秒 1080p60 有声样片作为能力证据 |

## 技术定义 (What)
一个面向编码 Agent 的 motion-design 技能包：Agent 拿到 brief 后自己写脚本、做动画、配乐、切镜、并**检查导出**。技能里不只放提示词，还放了一套本地 Python 工具（FFmpeg / skia / uharfbuzz），让 Agent 能渲染单帧、生成接触表、逐段比对节奏、播放「文字预演」后再开拍。

## 行业痛点 (Why)
生成式视频的产物不可评审：你拿到一个 mp4，既改不动也不知道哪里慢。动效尤其依赖「哪一秒是弱秒」「哪一处静得需要留白」这类只能被**测量**的判断。

## 旧范式 vs 新范式
- **旧做法**：给 Agent 一段 prompt → 得到一段视频 → 靠人眼通看 → 想改只能重生成。「交付物是不可编辑的黑盒」。
- **新范式**：交付物是「(影片, 可编辑源码)」二元组，且**验收工具与技能同包分发**：`tempo.py` 输出 pace.json 找弱秒、接触表逐帧看 handedness、导出后再跑一次 export review。改一个词（`ink = "Cobalt"` → `"Coral"`）→ 渲单帧确认调色 → 重渲。

## 生产力影响 (How)
把「AI 做视频」从抽奖变成可迭代工艺：Agent 有了**自检手段**，弱秒能被定位、能只重渲一段、能出一张接触表供人 10 秒内评审。对做产品公告片/解释动画的团队，等于把预算是按「改动次数」而非「生成次数」计价。

## 采用成本
- 时间：分钟级安装（`npx skills add Leonxlnx/cinetic --skill cinetic-studio`）；本地渲染依赖 `numpy scipy skia-python uharfbuzz opencv-python-headless` + FFmpeg(libx264/ffprobe)
- 学习曲线：需要理解 SKILL.md 的 brief 写法（参考 `examples/jump`、`examples/launch`、`examples/loop`）
- 成本：MIT，无订阅；样片音频素材另计许可

## 采用案例
- `examples/jump`：改一个颜色变量 → 单词跳跃、墨迹散开，用于演示「单帧先验证再全片」
- `examples/loop`：四秒无缝循环，作为「节奏可测」的最小样例
- 附带 `evals/studio.py` 在隔离副本上跑全链路测试，可 `--pack` 打包发布

## 风险/局限
- 生成质量仍取决于底层渲染器与 Agent 的方向判断，技能只提供**测量与验收**，不保证审美
- 依赖 Python + FFmpeg 环境；纯云端 harness 需自备渲染机
- 音频目录中的录音各有自己的许可条款，需逐条核对署名

## 核心线索
- GitHub：https://github.com/Leonxlnx/cinetic
- 首发来源：GitHub Trending (TypeScript, daily)
- 发布时间：v3.0.0，2026-12 中（trending 日 2026-12-20）
- 当前状态：活跃（1,319 stars today）
