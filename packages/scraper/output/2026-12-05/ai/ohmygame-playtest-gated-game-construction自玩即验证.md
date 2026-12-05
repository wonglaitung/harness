# OhMyGame — Playtest-Gated Game Construction

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ★★★★/5 | 把"Agent 自己试玩"立为交付门禁（不是可选 eval），并把素材重构成可互相引用的画布节点；交付物是 URL 而非仓库 |
| 采用广度 | ★★/5 | 有插件生态（Godot/Unity/Unreal/Cocos/Blender/Aseprite/Tiled + 微信/抖音小游戏）、支持 40+ provider 与 Claude Code/Codex/OpenCode、对外暴露 MCP；但发布仅数日 |
| 时间新鲜 | ★★★★★/5 | 2026-12-04 公开文档上线，处于 beta |
| 社区热度 | ★★★/5 | GitHub Trending 当日 +266 stars，Trendshift 收录；HN 尚无讨论 |
| **总体判断** | ✅ | **新范式（早期）**：验证语义下沉 + 素材图重构，两点叠加构成新类别 |

## 技术定义 (What)

一个把游戏开发全链路收进单应用的 Agent 工作台：

1. **Agent 回路**：写设计文档 → 写代码 → 实时预览运行 → 在可观看的窗口里**自己玩**（含实时 canvas 与 WebGL 游戏）→ 发现问题自行修复 → 再玩。途中可生成图像/视频/3D/音频、联网检索、调用 MCP 与插件。
2. **Canvas = 素材依赖图**：设计稿、图像、视频、3D、音频同板并列；节点互相引用（草图 → 更多美术 → 视频 → 绑骨 3D），成果落入 Asset Library 供游戏使用。
3. **Publish = 交付**：一键发布得到浏览器可玩链接，重发布更新同一链接；多人游戏的房间、玩家登录、存档、排行榜随发布附带。
4. **双向可拆**：既能用你自己的 Agent 驱动 OhMyGame，也能反过来让外部 Agent 通过 MCP 使用它的 canvas / 媒体生成 / 试玩。

## 行业痛点 (Why)

"AI 写游戏"的根本瓶颈不是代码生成质量，而是**没有人替 Agent 判定"这游戏能不能玩"**。同时美术—音频—3D—代码分散在多个工具里，集成成本吞掉全部时间收益。

## 旧范式 vs 新范式

- **旧做法**：prompt → 代码 → 人跑 → 人报错 → 再 prompt。验证全在人身上；素材手工搬运；交付物是代码。
- **新做法**：Agent 生成后**必须自己玩到能玩**才允许发布；素材是同板可引用的节点；交付物是一个带账号体系的 URL。

## 生产力影响 (How)

- 把"能不能跑通"这一层从人转移到 Agent，一个人可以闭环做到 设计→美术→代码→试玩→发布。
- 直接复用已有 coding agent 订阅（Claude Code / Codex / OpenCode），无按次 credits，边际成本可预测。
- 发布即带多人房间/登录/存档/排行榜，跳过"做完游戏还要搭后端"的第二个项目。
- 插件把已有引擎工程接进来（Godot/Unity/Unreal/Cocos），不是逼你换栈。

## 采用成本

- 下载桌面 App（macOS Apple Silicon / Windows x64；Windows 未签名，SmartScreen 会警告）；Intel Mac 与 Linux 在路线图上。
- 首次启动需接入 provider 或已有 Agent（App 不自带模型）。
- 主路径建议从 Web 游戏（Phaser / Three.js / R3F）起步。
- beta 期，官方自述"会有粗糙边缘"。

## 采用案例

- 官方展示的三款自研作品：互动电影（interactive film）、岛屿建造（island builder）、构筑类 Roguelike。
- 官方 Community 页面收录用户发布游戏，可在线直接游玩验证。

## 风险/局限

- **"自己玩通"的判据强度未知**：能玩 ≠ 好玩，自玩通过可能只证明"没有崩溃/能推进"，不证明质量。
- 素材生成依赖第三方模型，质量与成本随 provider 波动。
- 平台锁定风险：发布链路绑定官方托管（链接、Community 列表）。
- 单应用承载 设计/美术/代码/发布 全链路，任一环出问题都可能阻塞全部产出。
- beta 期，插件与引擎支持深度待验证。

## 核心线索

- GitHub：https://github.com/WhiteTowerAI/ohmygame
- 文档：https://www.ohmygame.ai/docs/
- 发现来源：GitHub Trending TypeScript 2026-12-05（+266 stars/day）
- 发布时间：2026-12-04 前后（beta）
- 当前状态：活跃开发中 / beta
