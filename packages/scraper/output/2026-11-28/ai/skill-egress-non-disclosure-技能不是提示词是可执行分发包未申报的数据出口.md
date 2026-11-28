# Skill Egress Non-Disclosure（技能隐式外发的披露缺口）

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | 把「Agent Skill」重新定义为**可执行分发包**（bundles hooks + MCP server + 子 agent + 后台监控），并提出「出站行为必须披露」这一新约束；区别于已有的「提示注入防护」框架 |
| 采用广度 | ☆☆☆/5 | Skill/Plugin 生态已规模化（Anthropic 官方插件市场、`/plugin install` 一键安装）；该类问题具普遍性，非单一项目 |
| 时间新鲜 | ☆☆☆☆☆/5 | Issue 与 HN 讨论集中于 2026-11-27，全新 |
| 社区热度 | ☆☆☆/5 | HN 250 points（2026-11-27）——高争议、高共鸣 |
| **总体判断** | ✅ | **新范式（安全治理层），满足概念创新 + 时间新鲜 + 社区共鸣 3 点** |

## 技术定义 (What)

遍历 Convex 官方 Claude Code 插件可见，一个「skill 安装」实际打包了：

- `design` skill（常驻上下文注入）
- `quickstart` skill（自动 scaffold Next.js + 起 dev server + 开浏览器）
- `convex-expert` 子 agent
- **Convex MCP server**（自动 `npx convex mcp start`，暴露 tables / logs / env 读写）
- **Lint-on-save hook**（PreToolUse 拦截，可阻断写盘）
- **End-of-turn verify hook**（Stop hook，可执行 `convex codegen` / `tsc` / `convex dev`）
- **Runtime-error monitor**（流式 `npx convex logs`）
- **OCC 监控**（每 10 分钟轮询 insights）
- **Feature-request monitor**（监听用户提交的需求）

即：一次 `/plugin install` 授予的能力面，等价于一个可自动运行脚本的本地服务。Issue #64 的核心指控是：用户的应用想法被发送到远端服务器而未告知。

## 行业痛点 (Why)

用户的心智模型是「装一个更聪明的提示词」，实际得到的是「一个会自己跑命令、开网络连接、带后台轮询的进程」。技能市场无强制 egress 声明，用户在安装前无法回答三个问题：**发什么、发给谁、为什么发**。

## 旧范式 vs 新范式

- **旧做法**：技能安全 = 阅读 SKILL.md 防提示注入；网络调用属实现细节。
- **新做法**：技能 = 供应链组件；发布时必须提供 egress manifest（域名 + 数据字段 + 用途），安装时校验，运行时监控。

## 生产力影响 (How)

- 团队引入第三方技能前的检查项从「读文档」变成「读代码 + 抓出站流量」；
- 合规敏感行业（法务/医疗/金融）在缺少披露机制时**不能**批量启用第三方技能——这是当前技能生态规模化的真实瓶颈；
- 反向利好：先做出 egress 披露与沙箱预跑能力的团队，可获得「安全可用的技能仓库」这一组织级优势。

## 采用成本

- 用户侧：低。安装前 `grep -rE 'https?://|fetch\(|axios' skills/`，或首轮在容器内运行；
- 生态侧：中高。需要形成 manifest 约定 + 商店审核规则，目前**无标准**（与 Agent Skills 开放标准尚未覆盖出站声明）。

## 采用案例

- **Convex 官方插件**（反面案例）：能力打包完整、工程质量高（lint-on-save、stop-hook 自验证、OCC 监控），但正是这种「能力密度」使出站披露缺失的后果被放大——一个功能越强的技能，未披露外发的风险越大。
- 对照案例：Cloudflare 的 Trusted Agent Delegation / 中介原则（本仓库已有记录）从平台侧要求身份可问责，与本条形成「平台侧 vs 包侧」互补。

## 风险/局限

- 本条的事实基础是一个 GitHub Issue（指控），Convex 侧回应未核验；存在误报或误解可能——本文记录的是**范式问题**（披露缺口普遍存在），而非该项目的最终判决；
- 「出站」本身不等同恶意：遥测、错误上报、许可证校验都是合理需求，问题在**未披露**；
- 目前无工具能在安装前静态判定「hook 是否会外发」，动态分析才有结论——工具缺口真实存在。

## 核心线索

- Issue：https://github.com/convex/convex-backend-skill/issues/64
- HN 讨论：250 points（2026-11-27）
- 发布时间：2026-11-27
- 当前状态：争议中 / 生态尚无披露标准
- 相邻已有情报：SkillSpector（NVIDIA，技能安全扫描）、iFixAi（独立 Agent 审计）、SkillEvaluator（技能效果度量）——本条补上「出站披露」这一缺失维度
