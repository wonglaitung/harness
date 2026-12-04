# Symphony — 工单即沙箱化 Agent 会话 (Ticket-as-Sandboxed-Agent-Session)

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | 把「工单」与「Agent 会话」合并为同一实体：工单文本即 prompt，Agent 回复即评论，人类回复以同一 session 续跑。且用 bubblewrap 给**每个回合**单独沙箱而非整个容器 |
| 采用广度 | ☆/5 | 单一作者项目，但显式复用既有 CLI Agent（OpenCode / OMP / pi / Claude Code），并桥接 Linear 与 GitHub Projects |
| 时间新鲜 | ☆☆☆☆☆/5 | Show HN 于本轮周期发布，属早期 |
| 社区热度 | ☆☆/5 | Show HN 44 分，低于 100 阈值；但设计完整度高（voice mode、Chrome 扩展、推送通知） |
| **总体判断** | ⚠️ | **观察中（概念创新 + 时间新鲜，社区共鸣不足）** |

## 技术定义 (What)

Symphony 是一个单文件 Python 守护进程：写一张工单，按 Start，它 clone 仓库、在 bubblewrap 沙箱里跑你已登录的编码 Agent，把回复作为评论贴回工单。你随时回复，Agent 从同一 session 的完整上下文继续。最多 10 个回合并行，各自独立 clone 与分支。没有数据库、没有账号、没有云服务——一张工单就是一个目录里的 JSON 文件。

三个值得记录的设计决定：

1. **沙箱边界是「回合」不是「实例」**。每回合重新进入 bubblewrap，可写工单自己的 checkout、工具缓存、Agent 自身状态；机器其余部分只读；SSH key、云凭据目录、Symphony 自身配置、其他所有工单全部隐藏。
2. **人机接口按「碎片时间」而非「工位」设计**。手机优先布局、PWA 安装、推送通知、语音模式（朗读待处理回复 → 听你口述 → 点 Send 才发送）。
3. **不发明 Agent**。复用用户已经登录的 CLI，模型只给短名，按工单选择。

## 行业痛点 (Why)

- 现有 Agent 编排产品要求你「在工位上盯着」：终端、IDE、长驻会话。
- 反过来，完全异步的后台 Agent 又丢了人类意图的及时注入——等你想回复时，Agent 已经跑偏了 40 分钟。
- 云端 Agent 平台要求把代码与凭据交给第三方。

## 旧范式 vs 新范式

- **旧做法**：Agent 会话是终端里的一个进程；人类的介入方式是打断这个进程。任务管理（Linear/Jira）与会话是两套系统，靠人脑同步。
- **新做法**：任务管理**就是**会话容器。工单列表即会话列表，橙色表示「轮到你了」。人类的作用是审批点，Agent 在每个审批点之间自主运行。

## 生产力影响 (How)

把「等 Agent」的时间从阻塞变成可交错。你在地铁上答一张工单的提问，Agent 继续跑，下一条通知再来。对单人开发者与小队维护多仓库场景，这是把 Agent 从「结对编程」转成「异步同事」的具体形态。

沙箱按回合重建这一点，比「整个会话一个容器」更接近真实威胁模型：Agent 的危险动作发生在具体回合内，隔离粒度应与之一致。

## 采用成本

低。`uvx symphony-agent` 即可；依赖 git、一个已登录的编码 Agent CLI、bubblewrap。无云成本。

## 采用案例

- 个人自托管：作者自用场景，手机端完成审批。
- 团队接入：给 Linear issue 打标签或设置 GitHub Projects 字段并移入 In Progress，同一套对话发生在 issue 评论里（一个守护进程用一个 tracker）。
- 浏览器采集：Symphony Capture Chrome 扩展把页面/区域/元素截图为工单附件。

## 风险/局限

- 单作者、早期项目；44 分 HN 说明尚未形成社区验证。
- 「无数据库」意味着并发与检索能力有天花板（JSON 文件 in a directory）。
- 语音模式需 Anthropic + Soniox API key，与其「无云」定位存在张力。
- 沙箱依赖 bubblewrap，Linux 为主；跨平台支持未验证。

## 核心线索

- 官网：https://symphony.stavros.io/
- GitHub：https://github.com/skorokithakis/symphony
- 首发来源：Show HN（44 分）
- 发布时间：本轮 Show HN 周期（2026-12 初）
- 当前状态：试验中
