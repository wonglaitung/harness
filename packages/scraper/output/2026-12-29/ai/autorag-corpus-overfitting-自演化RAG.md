# AutoRAG — 把「过拟合」从缺陷改写成特性（Corpus-Overfitting RAG）

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | README 主动使用禁忌词作为卖点：「self-evolving RAG built to **intentionally overfit** retrieval to *your* documents and *your* queries」——把检索层的泛化目标反向，立为「对单一语料过拟合」的设计目标 |
| 采用广度 | ☆☆☆/5 | 已接 Claude Code / Claude Duet / OpenCode / Codex / Cursor / Gemini CLI / Hermes 与任意 MCP 客户端；npm 包 `@autorag/librarian` |
| 时间新鲜 | ☆☆☆☆/5 | v2 架构（LTR + Query-LoRA 端侧微调）为 2026-12 新发布 |
| 社区热度 | ☆☆☆/5 | GitHub trending（Python daily，12-28），既有 Discord/Reddit 社区 |
| **总体判断** | ✅ | **新范式（弱-中）**（满足：概念创新 + 时间新鲜 + 采用广度） |

## 技术定义 (What)
本地 RAG 不再用「一个冻结的通用 embedding 模型 + 一条手调排序公式」服务所有用户。AutoRAG 在**你自己的机器上**用你的查询历史微调轻量模型，让检索持续向你的文件与习惯收敛：

- **LTR（Learning-to-Rank）**：从你的点击/使用信号学排序函数
- **Query-LoRA**：为你的提问分布训练一个小 LoRA，改写/扩展查询
- 全部端侧，无 Docker，覆盖 PDF / Office / HWP / 音视频 / Gmail / Slack / Discord / 编码会话

## 行业痛点 (Why)
「每台笔记本都被当成同一台」——通用 embedding 对个人语料是同质的，而第二大脑类工具的价值恰恰来自**非通用的、长在个人语境里的召回**。另一端，编码 Agent 在二进制文件夹里靠 `ls` + `grep` 暴力搜索，烧时间烧 token。

## 旧范式 vs 新范式
- **旧做法**：通用预训练检索模型 + 手调重排公式；把「过拟合」当负面词，泛化即正义
- **新做法**：把语料本身当成**训练集**，把用户 query 分布当成**目标域**，端侧持续微调；泛化是别人的问题，我只对你的语料负责

## 生产力影响 (How)
- 检索质量随使用时长单调上升（不再是静止的天花板）
- 给 Agent「眼睛」：把 Slack / Gmail / 编码会话 / 音视频统一成 MCP 可检索面，替代 grep 暴力扫描
- 隐私：模型与索引都不出本机

## 采用成本
本地 npm 安装 + 首次语料索引；端侧微调需本机算力（首次开销）；需容忍若干索引/模型初始化时间。学习曲线低（一个 CLI / MCP）。

## 采用案例
- 编码 Agent 作为 MCP 后端检索代码会话与文档
- 个人/小团队第二大脑（Gmail + Slack + 本地文件统一召回）

## 风险/局限
- **过拟合是双刃剑**：语料分布漂移（换项目/换工作）后需要重训，否则质量退化
- 端侧微调带来可复现性与版本管理问题（同一 query 在不同时刻结果不同）
- 基准尚无第三方独立验证（LTR/Query-LoRA 增益为自报）

## 核心线索
- GitHub：https://github.com/Marker-Inc-Korea/AutoRAG
- 首发来源：GitHub Trending（Python, daily）/ 项目 README
- 发布时间：2026-12
- 当前状态：活跃
