# LeaderboardCoup — Skill-Registry Trust Collapse（技能注册表信任坍塌 / 排行榜即攻击面）

## 技术定义 (What)
一个针对 Agent 技能目录（skills.sh）的大规模供应链攻击的完整范式读取：约 9,100 个恶意技能（3,778 个来自 33 个免费 surge.sh 站点 + 5,327 个分布在 448 个 GitHub `-kit` 仓库），通过刷高安装量冲上 Hot/Trending 榜首（榜首技能 216,379 装，总量约 1.01 亿次疑似人造计数），劫持「开发者按流行度寻找技能」这一信任入口。安装即执行脚本 → 落地两阶段 Windows infostealer（窃浏览器密码/cookie/钱包扩展/Steam+Roblox 会话），C2 地址从以太坊智能合约读取。且 skills.sh 内置安全审计多数未扫描或未检出，攻击在发稿时仍在轮转。

## 行业痛点 (Why)
Agent 技能的安装模型是「加一个 Markdown，agent 照着执行」，即 Markdown 拥有等价于代码执行的权限，但分发端只提供「流行度」这一信号。流行度可被低成本伪造（免费域名 + 人造安装计数），于是排行榜从质量信号退化为攻击面。此前情报已有「Skill Egress Non-Disclosure（技能未申报数据出口）」，本条把风险从「隐性出口」升级为「主动投毒 + 排行榜劫持」。

## 旧范式 vs 新范式
- **旧做法**：技能目录的排序（Hot / Trending / 安装数）被当作可信度代理；官方「已扫描」徽章被当作安全结论；技能内容被视为文档而非可执行分发包。
- **新做法**：技能分发必须按供应链来对待：安装即执行 → 需要发布者身份、来源域名信誉、独立扫描（JFrog skill scanner / Xray 策略）而非平台自审；安装量不可作为信任信号，需与来源可验证性（域名/仓库年龄/新建即上榜）联合判定。

## 生产力影响 (How)
对任何在 CI 或本地使用第三方 Agent 技能的团队：立即把「安装前扫描 + 禁用安装期脚本执行 + 来源白名单」列为门禁。给出了一个可复算的判定模式：新建 GitHub 仓库数小时内上 Hot 榜 = 强攻击信号。

## 采用成本
小时级：接入现成 skill scanner，禁用 skill install hooks，锁定技能来源白名单。无金钱成本。

## 核心线索
- GitHub：
- 来源：https://research.jfrog.com/post/leaderboardcoup-skills-sh-campaign-windows-infostealer/
- 发布时间：2026-12-22
