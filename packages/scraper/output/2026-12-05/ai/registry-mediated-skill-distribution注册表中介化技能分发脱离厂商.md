# Registry-Mediated Skill Distribution（注册表中介化：技能分发脱离厂商市场，且竞争厂商自家技能发布在对手的 Harness 里）

## 技术定义 (What)
把「Agent 技能/插件」的分发权从各家 Harness 内置的市场里剥离出来，交给独立注册表（Vercel skills.sh、Context7 ctx7、以及各 Harness 自己的 marketplace）。一个技能仓库只需写一份 SKILL.md，即可通过 5-6 个互不相干的安装通道抵达 Claude Code、Cursor、OpenAI Codex、Antigravity/AGY 等不同 Harness。配套变化是厂商侧的收口：Anthropic 把第三方插件提交从 GitHub PR 迁到单一端点 claude.ai/directory/manage，并让该目录在全部 Claude 产品间共享服务；同时 marketplace.json 收缩为只放自家插件，第三方改为 `strict: false` + 显式 `skills` 数组直接声明子目录技能。

## 行业痛点 (Why)
技能的载体（SKILL.md）已经跨厂商标准化了，但分发层没有：每个 Harness 一个市场，作者要为 N 个 Harness 维护 N 套安装路径，用户则被困在自己那家 Harness 的应用商店里。结果是「技能标准开放、技能供给碎片化」——标准赢了，生态没赢。反过来，厂商自建目录又带来新风险：目录成为单点审核权，且 slug 一旦发布就不能改名。

## 旧范式 vs 新范式
- **旧做法**：技能/插件作为 Harness 的内置应用商店条目：由该 Harness 的厂商审核、托管、分发，用户只能在自己的工具里发现，跨工具复用要么重写包装，要么手工 clone。
- **新做法**：技能作为供应商中立产物，由多个独立注册表并行分发；同时出现「竞争厂商把自家技能主动发布到对手的安装通道」这一反常现象。Google 的 gemini-skills README 里并列给出 skills.sh、Context7、AGY CLI、Claude Code `/plugin marketplace add`、Cursor `/add-plugin`、Codex `plugin marketplace add` 六条安装命令——第一方厂商在自己的文档里教用户用对手的 CLI 装自己的技能。

## 生产力影响 (How)
对技能作者：一份 SKILL.md 覆盖全部主流 Harness，维护成本从 O(N harness) 降到 O(1)。对用户：技能选择不再由你用的编辑器决定。对厂商：目录审查权与分发广度脱钩——你可以只审自家目录，但挡不住技能通过第三方注册表进入你的 Harness（安全边界必须前移到运行时，而非分发时）。附带一条可直接量化的收益：Google 报告加入 gemini-api-dev 技能后，Agent 生成符合最佳实践 API 代码的正确率在 Gemini 3 Flash 上达 87%，3.1 Pro 上达 96%。

## 采用成本
作者侧极低：仍是写 Markdown，加一行 marketplace 元数据。用户侧极低：一条 `npx skills add` 或 `/plugin install`。组织侧中等：需接受「技能可从非官方注册表进入」这一事实，并把信任判断从「谁审核了」改为「它声明了什么能力、运行时能约束什么」。厂商侧改造成本高：Anthropic 需要把 GitHub PR 流程整体迁移到 claude.ai/directory/manage，并处理 marketplace.json 的渐进收缩。

## 核心线索
- GitHub：https://github.com/google-gemini/gemini-skills
- 来源：https://github.com/google-gemini/gemini-skills
- 发布时间：2026-12-05
