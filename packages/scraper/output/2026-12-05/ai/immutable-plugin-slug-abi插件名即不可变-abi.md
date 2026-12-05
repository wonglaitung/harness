# Immutable Plugin Slug ABI（插件名即不可变 ABI + renames 自动迁移表）

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ★★★★/5 | 把"插件名"从展示字符串升格为**不可变 ABI**，并给出配套迁移机制（`renames` 映射 + 加载器透明改写）。这是包管理器踩了二十年才总结出的教训，被第一次写进 Agent 插件市场的显式契约里；同时用 `strict: false` + 显式 `skills` 数组解决"只有 SKILL.md 的仓库如何上架" |
| 采用广度 | ★★★/5 | 由 Anthropic 官方维护，Claude Code 插件系统原生读取；`displayName`/`renames`/skill-bundle 三种机制在同一份 marketplace schema 中生效 |
| 时间新鲜 | ★★★☆/5 | 提交入口迁至 claude.ai/directory/manage、marketplace.json 收缩为自家插件，属近期治理改版 |
| 社区热度 | ★★/5 | 未进 HN 高分榜；信号来自官方仓库自身（权威性高、扩散度低） |
| **总体判断** | ✅ | **新范式（治理层）**：不改模型、不改协议，改的是"生态标识符的稳定性契约" |

## 技术定义 (What)
把插件的安装标识（`name` 字段）定义为发布后不可变的 slug。改名会使用户已安装的插件在下次解析时以 `plugin-not-found` 失败，因此：UI 显示名改用独立的 `displayName` 字段；确需改名时在 marketplace 顶层登记 `renames` 映射，插件加载器在 sync 时把旧 slug 透明改写为新 slug。

## 行业痛点 (Why)
Agent 插件生态正在重演 npm/PyPI 的老问题：作者喜欢改名、拆包、合包，而用户端只存了一个字符串。要么永久占用废弃名，要么改名即大面积崩溃。此前没有任何 Agent 插件市场把"标识符稳定性"写成带迁移机制的硬约束。

## 旧范式 vs 新范式
- **旧做法**：插件名随作者意愿变动；破坏性由用户在 `plugin-not-found` 报错中自行发现；提交入口是 Git PR，审核与分发耦合在仓库内。
- **新做法**：`name` = 不可变 ABI，`displayName` = 可自由变动的展示层；改名必须登记 `renames` 表，加载器自动迁移；提交入口迁到集中式目录服务（claude.ai/directory/manage），实现"提交一次、跨 Claude 全线产品分发"。

## 生产力影响 (How)
用户：不必再担心作者改名导致安装崩溃，升级路径由平台保证。作者：只需填一份 marketplace 条目。平台：`renames` 表本身就是一份可审计的生态变迁账本——哪些插件被弃用、被合并、被换名，都能读出来；这是以前只能从下载量折线图猜测的信息。

## 采用成本
极低。用户 `/plugin install {name}@claude-plugins-official`；作者填条目。代价是失去"自由改名"的自由度，且必须接受审核入口从 GitHub PR 转移到平台表单（PR 不再被监控）。

## 采用案例
- **Anthropic 自家插件**：`/plugins` 目录逐 PR 校验，与 marketplace.json 是否列出无关。
- **Channel 插件**：Discord / fakechat / iMessage / Telegram 作为 `external_plugins` 分发。
- **Skill-bundle 插件**：仓库只有 `SKILL.md` 而无 plugin.json 时，用 `strict: false` + `skills: ["./skill-a", ...]` 直接上架；路径可跨多级子目录做精选子集，注册名为 `<plugin-name>:<skill-name>`。

## 风险/局限
- **安全责任外推**：README 明确说明 Anthropic 不控制插件内含的 MCP server、文件与其他软件，无法验证其行为或是否会变更——"安装前请自行确认可信"。
- **单厂商治理**：该契约目前只对 Claude 生态生效，与 MCP / Agent Skills 开放标准的关系未定义。
- **准入门槛转移**：从公开 PR 转到平台表单，透明度下降（第三方无法观察审核过程）。

## 核心线索
- GitHub：https://github.com/anthropics/claude-plugins-official
- 提交入口：https://claude.ai/directory/manage
- 插件文档：https://code.claude.com/docs/en/plugins
- 发现来源：GitHub Trending Python（weekly）
- 当前状态：活跃（官方治理中）
