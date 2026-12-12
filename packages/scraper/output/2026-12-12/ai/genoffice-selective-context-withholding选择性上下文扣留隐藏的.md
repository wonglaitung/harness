# GenOffice — Selective Context Withholding（选择性上下文扣留：隐藏的原文留在文件里，模型只看见具名占位符）

## 技术定义 (What)
把"文档里某个选区/单元格区域对模型不可见"做成编辑器的原语：你隐藏 Docs 的一段文字或 Sheets 的一片单元格，模型看到的是一个具名占位符，而原文字仍留在文件里、随时可以恢复。同时全链路 byte-preserving——只重写你真正编辑过的部分，其余字节原样保留，所以文件在 Word/Excel/PowerPoint 里继续正常工作。配套还有：AI 编辑落成 tracked changes + diff + 一键回滚；表格给的是活公式而不是粘贴的数字；提供 CLI、MCP server 与 agent skill，让 Claude Code / Codex / Cursor 直接读写本地 .docx/.xlsx/.pptx。

## 行业痛点 (Why)
给 Agent 一个 Office 文件，等于把整份文档（含客户名单、未公开财务、内部批注）一次性塞进上下文。现有对策都太粗：要么把整个文件传上去（全泄露），要么先手工脱敏出一个副本（原件与工作件立刻分叉，改完还要人工合回）。"我只想让 AI 改这一节，同时不让它看见那一节"——这个日常需求在产品层几乎没有表达方式。

## 旧范式 vs 新范式
- **旧做法**：上下文是全有或全无的：文件级权限（给/不给），或"另存一份脱敏副本"。脱敏副本一旦生成就与原件分叉，agent 的改动需要人肉搬回，且脱敏过程不可逆、不可校验。
- **新做法**：可见性成为文档内部的、可逆的、可分层的一等属性。原文从未离开文件（所以能恢复、能校验），模型侧只看到一个占位符句柄（所以能推理"这里有一块内容，但我读不到"）。更值得注意的是它显式声明了分层：隐藏只覆盖"本 App 的 AI"，CLI / MCP / 无头导出仍直读文件——这等于承认了"可见性边界取决于读取路径"，并把它写进 README 而不是藏起来。

## 生产力影响 (How)
让"把 Agent 放进真实办公文件"从高风险动作变成可控动作：可以只暴露需要改的那一节，其余作为不透明占位符存在，改完通过 tracked changes 审查、一键回滚。叠加 byte-preserving，Agent 输出的 .docx 能直接发给客户而不用担心样式被重写；叠加 CLI/MCP/skill，Agent 不必再"生成 Markdown 再让人粘贴"。

## 采用成本
中低。桌面三平台开源免费、自带模型可 BYOK；但要真正用在流水线里需要接受两点：(1) 导入是单向的——.odt/.ods/.odp、旧版 .doc/.xls/.ppt、Hancom .hwp/.hwpx 只读打开，保存一律写 OOXML，不回写源格式；(2) 隐藏机制的边界必须自己记住——绕过 App 走 CLI/MCP 就会看到被隐藏的字，这是设计声明而非 bug，但对合规场景是必须显式处理的口子。此外 20+ 语言的 README 与"world's first full-featured"的措辞需要打折扣看待成熟度。

## 核心线索
- GitHub：https://github.com/genspark-ai/genoffice
- 来源：https://github.com/trending/typescript?since=daily
- 发布时间：2026-12-12
