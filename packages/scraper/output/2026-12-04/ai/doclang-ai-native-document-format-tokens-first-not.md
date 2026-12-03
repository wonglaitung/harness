# DocLang — AI-Native Document Format (tokens-first, not render-first)

## 技术定义 (What)
DocLang 是一个为 LLM tokenizer 原生设计的文档格式标准（非转换器、非 API）。每个文档元素（标题、段落、表格、公式、图、音视频片段）都携带语义标签、bounding box 坐标和阅读顺序，表格用 OTSL 编码完整网格结构，治理元数据（PII 标记、RAG 权限、训练限制）内嵌在 <head> 而非 sidecar 文件。目标是把「文档表示」从适配渲染器改为适配模型读取。

## 行业痛点 (Why)
PDF 为印刷而生、DOCX 为编辑器而生、Markdown 为读者而生、HTML 为浏览器而生——没有一个是给机器读的。真实文档（合同、发票、论文、监管文件）进 AI 流水线时，parser 只能猜阅读顺序、把表格压成扁平文本、丢掉图片和元数据，导致「模型精度被文档质量卡住，而非模型质量卡住」，工程时间大量消耗在预处理上。

## 旧范式 vs 新范式
- **旧做法**：文档 → 通用 parser（PDF/DOCX 解析）→ 扁平文本/Markdown → 模型；结构信息在第一步就丢失，无法恢复，模型被迫从残缺输入里「脑补」结构。
- **新做法**：文档 → DocLang 结构化表示（语义标签 + 坐标 + 阅读顺序 + OTSL 表格网格 + 内嵌治理元数据）→ 模型直接消费，零翻译层、零后处理、零结构猜测；同格式向下兼容音视频等非文本模态。

## 生产力影响 (How)
把 RAG / 文档 Agent 的失败率从「parser 阶段」剥离出来，使精度瓶颈回到可优化的模型侧。同一份文档可按需只取表格、只取公式或只取文本，减少无关 token。治理元数据随文档走，合规（PII、训练授权）不再依赖外挂系统。

## 采用成本
低-中：Apache 2.0，Granite Docling V2 已开箱原生输出 DocLang，Docling 可转 Markdown/HTML/JSON。已有 PDF 存量需一次性重解析；自建 pipeline 需替换 parser 层。

## 核心线索
- GitHub：https://github.com/doclang-project/doclang
- 来源：https://doclang.ai/
- 发布时间：2026-12-04
