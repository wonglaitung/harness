# OpenClaw — 常驻同居式 Agent Harness（Agent Co-Residency）

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | 明确提出「Agent 住在你的电脑上」而非「云上聊天窗」，并把「本机常驻 + IM 即入口 + 记忆留本地 + 模型可插拔」四点绑定为一套完整教义；社区已把它称作 personal agent harness 的起点（"If it wasn't for OpenClaw we wouldn't have the massive progress across these kinds of personal agent harnesses"） |
| 采用广度 | ☆☆☆☆☆/5 | 生态级采纳：微软（Satya Nadella 公开合作帖、Microsoft Execution Containers 原生 Windows 支持）、OpenAI（可用 ChatGPT 账号登录并复用订阅）、X/xAI（开放 X API）、YC 官方背书 |
| 时间新鲜 | ☆☆☆☆/5 | 从周末项目到 GitHub 最高星标仓库不足 5–6 个月（YC 口径：under 5 months, 346k+ stars） |
| 社区热度 | ☆☆☆☆☆/5 | 346k+ stars，官方线下活动 3,300+ 人注册；首页社区案例涵盖 15+ Agent 跨 3 台机器、语音指导生产修复、单一助手统管邮件/消息/下单/通话/1Password 保险库 |
| **总体判断** | ✅ | **新范式** |

## 技术定义 (What)

一句话：**Agent 的部署位置，本身就是架构主张。**

托管聊天机器人的隐含前提是「Agent 是云上的一个函数，输入是你粘贴的文本」。OpenClaw 直接把这条前提推翻——Agent 是**你机器上的一个常驻进程**，输入是「整台机器的可触达状态」（文件、浏览器、已安装工具），输出是**真实副作用**（改配置、提 PR、发消息、下单）。

四个不可拆的支柱：

1. **本地常驻**：Mac / Windows / Linux 上跑，可开文件、驱动浏览器、调用已有工具
2. **消息即接口**：Web / 移动 / 桌面 App，或在 Telegram、Discord、WhatsApp、Slack 里直接对话，任务跨设备续接
3. **所有权归你**：免费开源、无 OpenClaw 订阅；记忆与设置默认留在本机
4. **模型可插拔**：托管模型或本地自跑模型皆可，费用只发生在你与模型供应商之间

## 行业痛点 (Why)

三重锁定让 Agent 停在「会说不能做」：

- **位置锁定**：在厂商服务器 → 碰不到本地文件与工具 → 只能处理粘贴内容
- **入口锁定**：必须去它的网站/App → 无法在你本来就在的 IM 里工作
- **所有权锁定**：记忆、设置、模型全归厂商 → 订阅绑定与迁移成本

## 旧范式 vs 新范式

|  | 托管聊天机器人（旧） | OpenClaw（新） |
|---|---|---|
| 跑在哪 | 他们的服务器 | 你的电脑 |
| 能碰什么 | 你粘贴/上传的内容 | 你的文件、浏览器、工具 |
| 在哪对话 | 他们的 App/网站 | 多端 App，或你自己的 IM |
| 用哪个模型 | 他们的 | 你选的托管或本地模型 |
| 花多少 | 看供应商与套餐 | 免费；模型费直接对供应商 |

- **旧做法**：把 Agent 当 SaaS，能力上限由「可粘贴的上下文」决定
- **新做法**：把 Agent 当本地常驻同事，能力上限由「授权范围」决定

## 生产力影响 (How)

范式转移的关键后果：**瓶颈从「模型能力」移到「权限设计」**。

官方 showcase 里的真实工作流已越过多轮对话的范畴：
- 15+ Agent 编队跨 3 台机器，清 10,000 封邮件 + 审 deck + 造 CLI 工具 + 优化 Google Ads + 编排 Codex worker（Discord 驱动）
- 个人 OS：时间块编排、从会议记录跑周复盘、会前简报、盯家庭学校截止日、解决日历冲突、开发票
- 遛狗途中语音下达：查失败的 Railway 构建 → 定位根因 → 改部署配置 → 重部署 → 修设计问题 → 提 PR
- 单一助手统管邮件、Beeper 消息、下单、提醒、建 GitHub issue、处理语音通话、并读写专属 1Password 保险库

对开发者的直接含义：Harness 的第一性问题不再是「怎么提示」，而是「**授权到哪一层、怎么兜底**」。

## 采用成本

- **上手**：一条 `curl -fsSL https://openclaw.ai/install.sh | bash`，自动装 Node.js 并引导 onboarding；覆盖 Debian/Ubuntu/Fedora/Arch/Raspberry Pi OS；亦支持 npm / beta / 源码构建
- **配置**：选模型供应商登录或贴 API key，或接本地模型
- **真正的成本**：权限治理。必须自行界定 Agent 可触碰范围，并配沙箱兜底（微软路线：Windows Execution Containers，实测「阻止了删除桌面所有文件」）
- **迁移成本**：低（开源、记忆本地、模型不锁定）

## 采用案例

- **微软**：Satya Nadella 公开合作帖「让 OpenClaw 在 Windows 上跑得非常好」；Microsoft Execution Containers 提供原生沙箱，企业内可安全运行
- **OpenAI**：Sam Altman「可以用 ChatGPT 账号登录 OpenClaw，把你的订阅用在那里」——托管订阅被桥接进本地 harness
- **xAI**：Elon Musk 宣布可通过 OpenClaw 访问 X API，目标「affordable without giving away the shop」
- **YC**：官方口径定为「从周末项目到 GitHub 最高星标仓库，不足 5 个月，346k+ stars」

## 风险 / 局限

- **本地常驻 = 最大攻击面**：Agent 拥有你用户账号的全部权限，一次提示注入即可触达文件与凭证；必须靠沙箱而非「信任模型」来兜底
- **权限治理无默认答案**：「你决定它能碰多少」既是卖点也是负担，企业落地需要自己的策略层
- **供应链集中风险**：346k stars 级的关注度同时意味着它是恶意 skill / 依赖投毒的首要目标
- **不适合原生云协作**：定位是「个人/小队自有机器」，多租户共享状态非其设计目标
- **模型费用不自带**：免费的是软件，不是推理；重度使用仍是可观成本

## 核心线索

- 官网：https://openclaw.ai/
- 安装：`curl -fsSL https://openclaw.ai/install.sh | bash`
- 集成：https://openclaw.ai/integrations
- Showcase：https://openclaw.ai/showcase
- 发布时间：约 2026 年中（不足 6 个月）
- 当前状态：**极度活跃**（346k+ stars，创始人 Peter Steinberger）

## 为什么这是新范式（判断依据）

1. **概念创新**：把「Agent 部署位置」从实现细节升格为架构教义，并给出可对照的四点教义表（跑在哪 / 碰什么 / 在哪对话 / 用哪个模型 / 花多少）；社区已用它命名整个类别（personal agent harness）
2. **采用广度**：微软、OpenAI、xAI、YC 四家独立组织在官方渠道公开集成或背书，且集成方向是「大厂产品接入本地 harness」而非反向
3. **社区共鸣**：346k+ stars（GitHub 最高星标仓库），线下活动 3,300+ 人注册
4. **时间新鲜**：首发 < 6 个月，尚未进入 12 个月成熟期

> 注：原计划的 `openclaw.ai/why-openclaw` 文档已 404，本篇所有论断改由官网首页（架构四支柱表 + 安装方式 + showcase + 多方背书）直接支撑。
