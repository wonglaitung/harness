# Draftmux — Draft-as-Target-Rendered-Artifact（草稿即目标格式的活预览件）

## 技术定义 (What)
一个专为「让 agent 写完最后那段给人看的话」而存在的编辑器。它在 agent 终端会话里用 /draftmux 分叉出子会话，子会话依据已有上下文写出第一稿；界面左侧写 Markdown，中间实时渲染成它最终的落地面貌（GitHub PR 预览 / Slack / 富文本 / 纯文本），右侧继续与「这份草稿的 agent」对话。支持选区级操作（选中一段 → 只要替换这一段）、一键复制为目标格式（⌘⇧C），或交还给 agent「done, file the issue」。

## 行业痛点 (Why)
agent 有完整上下文，所以它应该来写 PR 描述、issue、Slack 更新——但用标准 agent 聊天 UI 反复打磨一段成品文字极其糟糕：聊天窗口不是编辑器，看不到目标格式，改一句要重生成整段。

## 旧范式 vs 新范式
- **旧做法**：在 agent 聊天框里贴需求 → 得到一大段文本 → 复制到 GitHub/Slack → 发现格式不对 → 回聊天框让它重写 → 再复制。编辑器与 agent 是分离的两个应用。
- **新做法**：交付物成为独立的一等工件（draft）：有自己 fork 出来的 agent 会话、自己的目标渲染预览、自己的选区级 diff 语义。编辑器不再是「写代码的地方」，而是「人机共同定稿最后一份给人看的产物」的地方。draftmux README.md 可为任意文件起一个以该文件所在目录为工作区的 draft 会话。

## 生产力影响 (How)
把「agent 写完 → 人改到能发」这段最耗神、最容易被忽略的收尾工作从聊天框搬进编辑器，减少往返重写；对 PR 描述/issue/Slack 公告这类高频交付物，等于砍掉固定的一段摩擦成本。

## 采用成本
极低：curl 一行安装脚本，或 `draftmux README.md` 直接开；与现有 harness 会话通过 /draftmux 斜杠命令衔接，无需迁移工作流。

## 核心线索
- GitHub：https://github.com/raine/draftmux
- 来源：https://draftmux.raine.dev/
- 发布时间：2026-12-03
