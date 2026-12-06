# Learnings-as-Committed-Context（决策作为可提交上下文对象 + 变更前决策冲突检查）

## 技术定义 (What)
Trail-Code（原 graft）把编码 Agent 的上下文拆成两层，且两层都是**本地文件**：① graft map 用 tree-sitter 静态解析整个仓库（每个文件、函数、谁调用谁），不含模型、不需 API key，代码变动（含未提交改动）自动刷新，给出「改这里会破坏什么」的影响半径；② Learnings 把会话中得出的结论、被纠正的做法、被排除的方案存成可读文件——关于代码的随代码一起 commit，关于个人的留在本机 ~/.trail。关键机制是 `trail check`：在提 PR 之前，如果 Agent 的改动推翻了队友已经记录的决策，它会引用「谁、为什么」当场报警。

## 行业痛点 (Why)
每个新会话的 Agent 都从零开始：盲搜、开错文件、猜代码接线方式；队友上周已经想清楚的事，今天的 Agent 又要重新踩一遍；更糟的是它会**默默撤销队友的决策**，因为根本不知道那个决策存在，直到 merge 时才发现冲突。

## 旧范式 vs 新范式
- **旧做法**：CLAUDE.md / AGENTS.md：一份手工维护、越写越长、没人更新的提示词文件。它是「一个人的静态记忆」，无法区分「这是谁的决策」「这条还成立吗」「这次改动是否在拆它」。
- **新做法**：上下文变成两件可版本化的制品：结构图（机器生成、可再生、进 .gitignore 的缓存）+ 决策记录（人/Agent 生成、进 git、带归因）。上下文不再由人写提示词，而是 Agent 在会话中自动落盘；且决策记录带**否决权**——`trail check` 在 PR 之前做一次「决策冲突检测」。

## 生产力影响 (How)
作者公布 162 次运行的同任务对照：工具调用 -46%、未缓存输入 token -42%、耗时 -60%、成本 -32%，正确率份额持平；SWE-bench Verified 50 个真实 issue 上 33/50（66%）vs 冷启动 27/50（54%），且 token 少 23%。核心价值在于把「重复探索」和「撤销队友决策」两类纯损耗直接消掉。

## 采用成本
`npm install -g @trailhq/trail-code && trail init`，需要 Node 22.3+；一次 init 约 1 分钟（会读你 n 往的 Claude Code 会话，找出你重复交代过两次以上的内容）。团队模式需 commit `.claude` `.mcp.json` `.trail` 四个路径。无常驻进程、无服务端。

## 核心线索
- GitHub：https://github.com/trailhq/Trail-Code
- 来源：https://github.com/trending/typescript?since=daily
- 发布时间：2026-12-06
