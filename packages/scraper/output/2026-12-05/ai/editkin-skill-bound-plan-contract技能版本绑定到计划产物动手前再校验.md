# Editkin — Skill-Bound Plan Contract（技能版本绑定到计划产物）

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | 明确一句："Editkin binds the selected Skill and its workflow contract to the plan and checks for changes again before applying it." 把技能变成计划的**一等依赖**并做执行前漂移校验，业界少见 |
| 采用广度 | ☆☆/5 | 配套 Video Autopilot Kit 已公开供 Codex / Claude Code / MCP Agent 使用；尚属早期单一实现 |
| 时间新鲜 | ☆☆☆☆☆/5 | 社区源码版止于 0.15.0-preview.20261029；2026-11 起转为「免费专有」分发，属首发期 |
| 社区热度 | ☆☆☆/5 | GitHub Trending TypeScript 单日 **+133 stars** |
| **总体判断** | ✅ | **新范式** |

## 技术定义 (What)

Editkin 是 local-first 视频剪辑器（可编辑时间轴、共享 EditGraph、结构化 AI 命令）。配套 **Video Autopilot Kit** 向 Agent 提供编辑规则 + 公共设计参考：Agent 读 Kit → 检查素材 → 用 Editkin 的本地 MCP 工具 prepare / audit / apply / render 一个**可编辑的 v4 计划**。分工清晰：**Editkin 是剪辑引擎，Agent 做编辑决策。**

核心创新是一句工程约束：

> Editkin binds the selected Skill and its workflow contract to the plan and checks for changes again before applying it.

即：计划不是「Agent 输出的 JSON」，而是 **(产物) + (生成它时所用技能及其工作流契约)** 这个二元组。中途技能被改、被升级、被换成另一个 Kit → 绑定失效 → 计划在落地前被拦下。

## 行业痛点 (Why)

Agentic 工作流有一个隐蔽的中间态：长任务里「产出计划」和「执行计划」相隔几分钟到几小时。这期间 SKILL.md / 规则文件 / 设计 profile 很可能被改动（用户自己调了规则、仓库更新、或加载了同名技能）。结果：计划按旧规则生成、按新规则执行，出问题无法判断是模型差还是规则换了。

现有做法对此完全无感——计划不带「我按哪版规则生成」这一信息，**既不能审计，也不能在生产前拦住漂移**。

## 旧范式 vs 新范式

- **旧做法**：Agent 读规则 → 生成计划 → 直接执行。计划是自包含快照但不记录规则版本；技能被视为「会话开头读一次的静态上下文」。
- **新做法**：技能成为计划的**一等依赖**并被钉住。执行前做**漂移校验**——技能变了就让计划失效并重新生成。技能的版本语义从「初始上下文」升级为「可锁定的构建输入」。

## 生产力影响 (How)

把软件工程里「锁文件 + 可复现构建」的纪律移植到 Agent 技能上。一旦接受「技能是依赖」：

- **可审计**：任何产物都能回答「按哪版规则做的」。
- **可回滚**：规则改坏了，能定位受影响的产物。
- **可并行**：两人用不同技能版本跑同批素材，产物不会混为一谈。
- **可测试**：技能升级可跑回归，而不是靠感觉。

对做 Agent 平台 / 技能市场的人尤其关键：**技能需要版本号和锁文件，否则它不是一个可分发的工程构件。**

## 采用成本

- 使用：Node ≥ 22（桌面版还需 Rust stable + 平台媒体运行时）；把 `EDITKIN_VIDEO_AUTOPILOT_SKILL` 指向 Kit 的 `codex-skill/video-autopilot/SKILL.md`，以 `npm run mcp` 接入 Agent MCP 配置。
- 迁移：概念落地很轻（计划里存技能指纹 + apply 前比对），但要改计划 schema。

## 采用案例

- **自动剪辑**：Agent 读 Kit → `prepare_floating_frame_scene` 把运镜场景编译成审计过的 v4 计划命令 → 人类在可编辑时间轴上复核 → apply。视觉质量仍需人工评审（README 明确不保证）。
- **浏览器试玩**：`npm run build` 提供纯浏览器版，可导入素材、预览、编辑时间轴；但渲染与 Whisper/FFmpeg 工作流需桌面版。

## 风险/局限

- **项目分发方式变化**：社区源码停在 0.15.0-preview.20261029，0.16.0 起为「免费但专有」软件。可作为范式参考，但不宜作为长期可依赖的开源基座。
- 真实素材与画质仍需人工复核；官方签名安装包尚未发布。
- 单一实现，尚无第三方复刻「技能绑定计划」这一机制的证据。

## 核心线索

- GitHub：https://github.com/Hao0321/Editkin
- 配套 Kit：https://github.com/Hao0321/video-autopilot-kit
- 首发来源：GitHub Trending (TypeScript, daily) +133 stars
- 发布时间：0.15.0-preview.20261029 为最后一版社区源码；0.16.0 起转专有分发（2026-11）
- 当前状态：活跃但许可收紧
