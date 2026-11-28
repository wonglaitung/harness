# QMD — Context-Tree Hybrid Search（上下文树 + 类型化子查询路由的本地检索层）

## 技术定义 (What)
QMD 是一个完全跑在本地的 Markdown/文档检索引擎（Node/Bun + node-llama-cpp + GGUF）。它把一次查询拆成「类型化子查询」并显式路由：lex 走 BM25 全文检索，vec 与 hyde（假设性文档扩展）走向量检索，原始查询同时打两个后端，结果用 RRF（倒数排名融合）合并后再用本地 LLM 重排。真正的概念增量是「上下文树」（context tree）：给 qmd:// 下的集合/路径挂一段自然语言上下文说明，当该路径下的子文档命中时这段说明一并返回给 LLM。它同时暴露 MCP server（stdio + HTTP），把检索能力变成 Agent 可直接调用的工具。

## 行业痛点 (Why)
Agent 的记忆与知识库检索通常是「向量库 + 黑盒相似度」：命中片段缺路径语义，LLM 不知道这段文字属于「个人笔记」还是「工作会议」还是「公司文档」，容易在错误语境下做选择；同时云端 embedding/rerank 带来隐私与延迟成本。QMD 用本地模型 + 路径级上下文注释来同时解决「语境缺失」和「数据出不出机器」。

## 旧范式 vs 新范式
- **旧做法**：Agent 检索 = 向量数据库（Pinecone/Qdrant 等）+ 单一 embedding 召回 top-k，rerank 交给云端 API；上下文靠 prompt 里手写说明，与检索结果无语义绑定。
- **新做法**：Agent 检索 = 本地三路检索（BM25 / 向量 / HyDE）经 RRF 融合 + 本地 LLM 重排，检索结果随「路径上下文树」一起返回，让模型拿到「这段内容属于哪个语料域」这一层信号；检索本身以 MCP 端点为载体，成为 Agent 的一等能力。

## 生产力影响 (How)
对做本地优先 / 隐私敏感 Agent 的开发者价值明确：一份 npm 安装即可获得「搜索 + 取文 + 批量 glob + 元数据过滤 + 索引健康」五个 MCP 工具，不需要自建索引管道；上下文树让同一批 Markdown 语料在多 Agent 场景下被正确区分，减少「检索到了但用错」的失败。CLI 的 --json / --files --min-score 输出为 Agent 管道量身定制。

## 采用成本
npm/bun 全局安装即用，无服务端；需要本地 GPU/统一内存跑 embedding + rerank 模型（首次会下载 GGUF）。学习成本主要在配置 collection / context / embed 三件套，约半小时。MCP 集成在 Claude Desktop / Claude Code 里是几行配置。

## 核心线索
- GitHub：https://github.com/tobi/qmd
- 来源：https://news.ycombinator.com/item?id=46689289
- 发布时间：2026-11-28
