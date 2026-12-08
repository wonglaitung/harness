# Bento — Answer-as-Runnable-Lesson（答案即可运行课）

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | 把「解释」的交付物从**文本**改为**可运行、可改、逐行对照的课程**；并把任意 GitHub repo 编译成「一张全景图 + 可点击部件 + 工具带 + 热点 + 全部文件 + 学习路径」。作者明确划线：DeepWiki / Google Code Wiki 是「给已会写代码的人写文档」，Bento 是「先图、再白话、最后可运行课程」 |
| 采用广度 | ☆☆/5 | MIT 开源、Product Hunt featured、提供 README 徽章（Explore in Bento）形成「被引用即被索引」的反向采用路径；暂无第三方项目集成证据 |
| 时间新鲜 | ☆☆☆☆/5 | Show HN 首发 2026-12-08（< 1 周） |
| 社区热度 | ☆☆☆/5 | Show HN **171 points**；Product Hunt featured。分数达标，评论数未验证，故按完整口径（≥100 分 + ≥20 评论）计为部分满足 |
| **总体判断** | ✅ | **新范式（观察中）—— 概念创新 + 时间新鲜已满足 2 维** |

## 技术定义 (What)
用户提问 → 模型写出「课程」（不是答案），由本地沙箱（真实 CPython 编译为 WebAssembly）真实执行，每行代码旁附白话解释，且可现场改参数看结果变化。另一半能力是把公开 GitHub 仓库变成**蓝图**：整库一张图，点任一部件看到真实文件与该部件的技术选型理由（toolbelt）、脆弱点（hot spots）。

关键工程细节：Bento 驱动 Mac 上**已登录**的官方 AI CLI（`claude` / `codex` / `agy|gemini` / `copilot`），并**关闭其工具权限**，使模型只能产出文本 → 复用用户已有订阅，无需 API key。

## 行业痛点 (Why)
现有 AI 编程助手「说」而不「示」：答案不可运行、不可修改、不可自证。学习者被迫在「玩具教程」与「真实代码库」之间跳崖——中间那段（把环境跑起来、把抽象对上真实文件）没有任何工具负责。

## 旧范式 vs 新范式
- **旧做法**：读文档/教程 → 回家自己复现 → 跑不起来再去社区求助。理解代码库 = 读 AI 生成的 wiki（产出是给开发者的文档）。
- **新做法**：答案**自带执行环境**，解释与执行在同一屏内绑定；理解代码库 = 点开图上的一个部件，直接落到真实文件。课程可提交、可回放。

## 生产力影响 (How)
- 学习者侧：环境搭建成本归零（浏览器内 WebAssembly，无安装）。
- 生态侧意义更大：这是「**答案必须可执行/可验收**」这一产物形态的消费级先例，与 eval / harness 领域「deliverable-grade（交付物级）」趋势同构——一旦解释必须能跑，模型的「说得像」就不再计分。
- 对工具作者的可复用指令：README 加 `Explore in Bento` 徽章，等于把项目纳入「可被反向索引」的第三方目录。

## 采用成本
免费、MIT、无账号、无遥测（app 内无 analytics）。Mac 原生 app（macOS 13+，含 Intel）或浏览器 `/try`；复用已有 Claude Pro/Max、ChatGPT Plus/Pro/Business、Gemini AI Pro、GitHub Copilot 订阅——零增量账单。自行构建：Node 20+ 与一个已登录 AI CLI。

## 采用案例
- 学习者：从「Uber 如何找司机」「哈希环为何瞬时」这类问题拿到可跑课程；34 道面试题从 10 个元素压到 10 亿个，现场看排序竞赛。
- 项目作者：在 README 挂徽章，让访客以「拆解」方式首次接触项目（截图中的示例为 T3 Code）。

## 风险/局限
- **依赖本机已登录 CLI**：无订阅或 CLI 变更（输出格式/权限参数）即失效，属供应链脆弱点。
- 「蓝图」的 import 级追踪仅覆盖 JavaScript / TypeScript / Python / Go；其他语言退化为按目录映射，质量断崖。
- 课程质量随模型波动，无自动验收（MEMORY 中「Checklist-Carrying Generation」缺失）。
- Windows 构建未签名；Linux 无原生 app。

## 核心线索
- 站点：https://takeitapart.app/
- 对比页（自陈差异）：https://takeitapart.app/compare/
- GitHub：https://github.com/lhz56/bento
- 首发来源：Show HN（https://takeitapart.app/），2026-12-08，171 points
- 当前状态：活跃（v0.3.9 迭代中，Product Hunt featured）
