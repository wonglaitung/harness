# Google Workspace AI Tools Addendum — Declared-Agent Gate + Memory-Retention Cap

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆☆/5 | 首次由超大平台把「是不是 AI Agent」立为 API 访问权的**一等分类维度**：OAuth client 必须自声明 "Use this client for an AI-powered agent"，未声明者被 MCP 服务器直接拒绝（2026-11-11 起生效）；2027-02-01 起，任何「由 AI Agent 驱动」的工具**必须**经 Google MCP 访问 Workspace，REST 直连一律降为 Standard 配额并构成违约。同时给「Agent 记忆」设硬上限：vector embeddings / memory indexes / user profiles / 组织图谱被归入 "Google Technical Information"，最长保留 30 天 |
| 采用广度 | ☆☆☆☆/5 | 覆盖面极广：Gmail / Drive / Docs / Sheets / Slides / Calendar / Chat / Tasks 八个 Workspace MCP 服务器同日 GA；条款对**所有**第三方集成与自建脚本生效（含 Apps Script、service account、社区 gws CLI） |
| 时间新鲜 | ☆☆☆☆☆/5 | 2026-11-24 GA 与条款公布，2026-11-26 引发讨论；强制日 2027-02-01 |
| 社区热度 | ☆☆☆☆/5 | Hacker News 275 points（标题即点出杀手细节：「The Gmail One Can't Send Email」） |
| **总体判断** | ✅ | **新范式（平台治理 / 协议准入层）** |

## 技术定义 (What)

Google 在 Workspace API 条款中新增《Workspace AI Tools Addendum》，引入三重机制：

1. **自声明门（Declared-Agent Gate）**：OAuth client 新增复选框「Use this client for an AI-powered agent」。MCP 服务器拒绝未勾选的 client；截止日前未标记的旧 client **永久**保持非 Agent 身份，持有者必须重建 client。
2. **MCP 收口（MCP-Mandated Surface）**：2027-02-01 起，Agent / AI Harness / 由模型驱动的工具只能通过 Google 官方 MCP 服务器访问 Workspace。REST 直连对 Agent 降为 Standard 配额（且技术上仍通，但违约）。
3. **记忆保鲜期（Memory Retention Cap）**：Workspace 数据仅可「为完成用户当前授权任务」处理，断开即删；由 Workspace 数据构建的向量嵌入、记忆索引、用户画像、组织图谱，Google 可限制保留 **30 天**。训练 / 微调 / 蒸馏 / 评测一律禁止。

## 行业痛点 (Why)

此前 Agent 与普通脚本共享同一套 OAuth 凭据与配额，平台**无法区分**「一个 nightly 备份任务」和「一个会读你全年邮件、建长期索引、可能外发邮件的自主 Agent」。这带来三类风险：

- **能力外溢无法追责**：Agent 可以用与人类相同的权限做人类没想到的事，平台只能在事后封号。
- **记忆无限期沉淀**：Agent 产品靠「长期索引你的 inbox」形成护城河，但用户与平台都无法审计这些派生物里存了什么。
- **配额被 Agent 掏空**：Agent 的高频重试把项目级配额当免费计算，人类用户被挤占。

## 旧范式 vs 新范式

- **旧做法**：一个 OAuth client 通吃。配额按项目算，权限按 scope 算，用的人（或 Agent）不区分。Agent 想记多久记多久。谁有 partner 关系靠私下谈。
- **新做法**：**「你是 Agent 吗」成为准入的第一道门**。Agent 走一条被收窄的、能力经过裁剪的 MCP 通道；记忆变成**有 TTL 的资产**（最多 30 天，需定期重建）；「谁能做更多」从私下谈判变成公开的 partner 名单（Anthropic 的 Claude Workspace connector 可发信/回信/转发，独立开发者只能留草稿）。

## 生产力影响 (How)

- **对 Agent 产品**：长期记忆架构必须改成「可重建」设计——索引变成 cache 而非数据库。任何依赖「一次性建好 inbox 索引吃三年」的产品假设失效。
- **对独立开发者**：同一份用户授权，能力却因 partner 身份而不同。这会推动「Agent 能力分级」成为产品设计的一部分。
- **对平台方**：这是一份可复制的模板——先自声明、后强制通道、再设记忆 TTL。任何持有敏感数据的大平台（云盘、邮箱、ERP、医疗）都可以照抄。
- **配额现实**：Standard 免费层每项目每产品 5000 次 MCP 请求/天；一次 `search_threads` 算 10 次 → 实际每天只有 **500 次搜索**，且是项目级共享。小团队多用户产品会立刻撞墙。

## 采用成本

- 迁移窗口极短：2026-11-24 到 2027-02-01，约 **两个月**。
- 需重做 OAuth client（旧 client 无法补标）、改造为 MCP 调用、重算配额模型、重建记忆层为可 TTL 过期。
- Gmail / Drive 的 MCP 覆盖面明显落后 REST：Gmail 缺 send / reply / forward / 改草稿 / 附件下载 / push notification；Drive 缺 move / rename / share / trash / 评论。真实工作流会被切断，而非仅仅变慢。

## 采用案例

- **Anthropic Claude Google Workspace connector**：已宣称支持发信、回信、转发、移动与删除 Drive 文件——正是公共 MCP 服务器缺失的能力。说明 partner 通道已先行落地。
- **社区 `gws` CLI**：README 已把 Agent 用途导向官方 `gwscli`（「为 Agent 精选的命令集」），生态开始自我迁移。
- **反例（边缘地带）**：service account 的 domain-wide delegation 与 Apps Script 内置 client **都无法**设置 agentic 标记，前者仍会触发审批提示，后者需自建 client。

## 风险/局限

- **检测机制未公开**：Google 只说了「自声明优先」，对绕过声明直连 REST 的 Agent 如何识别没有交代。执行力度是这套范式的真实变量。
- **定义极宽**：「AI Harness」或「由模型驱动」可能覆盖「把你的 inbox 喂给 LLM 的个人脚本」，业余用途未被正面回应，存在执法不确定性。
- **能力不对称固化**：partner 门槛与资格未公开，且无时间表。这可能把「Agent 能做什么」变成商业谈判结果而非技术结果。
- **定价结构偏向 REST**：Scaled 层 MCP 从第一次请求就计费，REST 却有巨额免费额度（Gmail 每天 7000 万轻量请求），与「必须走 MCP」的强制方向存在张力。

## 核心线索

- 条款原文：https://workspace.google.com/terms/ai-tools
- 技术说明：https://developers.google.com/workspace/tools-safety
- 配额页：https://developers.google.com/workspace/gmail/api/guides/quotas
- 首发来源：Hacker News 275 points — https://techstackups.com/articles/google-workspace-ai-agents-mcp/
- 发布时间：2026-11-24（GA + 条款）；强制生效 2027-02-01；Scaled 层计费 2027-04-01
- 当前状态：已生效（自声明门），强制期倒计时中
