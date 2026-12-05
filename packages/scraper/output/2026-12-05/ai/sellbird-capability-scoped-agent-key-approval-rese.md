# Sellbird — Capability-Scoped Agent Key + Approval-Reserved Action Class

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | 把「应用操作」显式切成 Agent 可执行类 / 人类独占类，并用两套凭证（agent 专属窄权限 key vs dashboard token）在凭证层强制该划分；审批权不靠提示词 |
| 采用广度 | ☆☆☆/5 | GitHub Trending Python 单日 **+291 stars**，Trendshift 收录；0.5 版已同时接入 Claude Code、Claude 桌面、Codex 三处宿主 |
| 时间新鲜 | ☆☆☆☆☆/5 | 项目原名 Harvey，2026 年改名为 Sellbird；0.5 版「inside your agent」为最新发布 |
| 社区热度 | ☆☆☆/5 | GitHub Trending 291 stars/day 属当日高位；HN 主榜未见（分发偏 X + Trendshift） |
| **总体判断** | ✅ | **新范式** |

## 技术定义 (What)

Sellbird 是一个开源 outbound 销售平台，但它不是又一个 SaaS 后台，而是「长在你 Agent 里」的应用：在 Claude Code / Claude 桌面 / Codex 里执行一次 `sellbird connect`，之后直接用自然语言问 Agent「What needs me?」「What did you do overnight?」，Agent 在对话里回一张卡片，点一下在侧栏打开同一个应用。

核心结构创新是把应用的全部操作**划分成两个动作类**，并用**两套凭证**强制这个划分：

| 动作类 | 谁来做 | 凭证 |
|--------|--------|------|
| 读一切、起草、规划、解释、说明为什么选中这个人 | Agent | Agent **自己的、能力受限的 key**（never your dashboard token） |
| approve、send、buy、resume | 只由人类，在应用内点击 | dashboard token（Agent 拿不到） |

Agent 的每次调用都被记录，并且有一个总开关可以随时掐断。

## 行业痛点 (Why)

把 Agent 接进有真实副作用的业务系统（发邮件、花钱、签合同）时，现有两种做法都不成立：

1. **靠提示词自律**——在 system prompt 里写「发送前必须先向用户确认」。这在被注入、被长上下文稀释、或被用户自己诱导的会话里随时失效，而失败一次的代价不可撤回（邮件已发出）。
2. **给 Agent 完整账号**——直接把 dashboard token 交给 Agent，等于把整个后台的权限面暴露在一次 LLM 会话里。

结果是绝大多数业务应用停在「给 Agent 一个只读 MCP」，Agent 能读不能做。

## 旧范式 vs 新范式

- **旧做法**：应用是独立后台 → 人类登录 → 人类按全部按钮。想接 AI，就在外面包一层 API/MCP，共用同一个全权 token；「别乱发邮件」只能写在提示词里，或靠人工二次核对发件箱。
- **新做法**：应用嵌进 Agent 对话（Agent 是主入口，应用是侧栏活页）→ 凭证按**动作类**切分：Agent 持能力受限专属 key（可读可起草，不可发不可买），人类持独占动作集。审批权由**密钥带宽**保证，而非模型自觉。附带完整调用审计 + 一把「立即切断」开关。

## 生产力影响 (How)

提供一个可复用的权限架构模板：**要区分动作类，而不是只区分数值限额**。

一旦「发送 / 支付」这类不可撤回动作在凭证层面被排除在 Agent 钥匙之外，Agent 的错误就从「不可挽回的事故」降级为「一堆等着你点的草稿」。工程上这只是几十行改动（为 Agent 单独签发窄 key、把不可撤回动作收进独立端点、记录调用日志），但换来的是能放心把 Agent 放进日常业务流程。

分发侧还有一个细节值得注意：整个应用被设计成**适配窄侧栏**（"It fits a phone and the narrow side panel of an agent app the same way"）——UI 的第一等约束变成了 Agent 宿主的容器宽度，而不是桌面浏览器。

## 采用成本

- 上手：`curl` 安装 + `sellbird connect` 一次，跑在你已付费的 Claude/ChatGPT 计划上，默认「不批准不发信」。
- 改造：若把这个模式搬到自己产品，需把 API 拆成 agent-scoped / human-only 两套凭证与端点，并给 Agent 建调用日志。
- 付费源（找公司/验证邮箱）有成本；免费路径是 OpenStreetMap。

## 采用案例

- **Outbound 场景**：Agent 找到公司 → 读该公司官网识别购买信号（无模型调用、零成本）→ 起草个性化冷邮件 → 停在「等你点 Approve」。Agent 侧只到草稿为止。
- **`What needs me?` 卡片**：Agent 把「它做了什么 / 什么等你点头 / 各 campaign 进度」压缩成一张卡，替代了登录后台翻五个页面。

## 风险/局限

- 依赖宿主 Agent 的会话完整性；若 Agent 被注入诱导「调用应用的发信端点」，需要凭证层的强制（这正是该设计的防线，但需实测）。
- 项目从 Harvey 改名，历史引用可能指向旧名，第三方集成生态尚早。
- outbound 冷邮件本身有合规与送达率风险，与范式无关但影响实用价值。

## 核心线索

- GitHub：https://github.com/ethanplusai/sellbird
- 官网：https://sellbird.ai
- 首发来源：GitHub Trending (Python, daily) 单日 +291 stars
- 发布时间：0.5 版「inside your agent」；项目前身为 Harvey
- 当前状态：活跃（Trendshift 收录，托管版 sellbird.ai 即将上线）
