# Portable Markdown (PMD) — Layout-Recorded Document Format（布局可记录、可逐字节复算的文档格式）

## 技术定义 (What)
PMD 是一种"正文即 Markdown、排版可被记录并复算"的文档格式。文件里同时装着：Markdown 正文（机器零抽取、零 OCR 即可读取结构）、一小撮 CSS 子集（字体/边距/分页/页眉页脚）、内嵌字体与图片（文件外无任何依赖）、表单元格公式（如 is="qty * price"）、表单字段、注释层、签名预留位。关键在于两点：(1) 排版规则被规定到"每一次除法的整数舍入"，因此任何人都能重排出同样结果并逐字节比对；(2) 文件可以把"每个词在哪一页哪个位置"写回自己的 layout section（pmd record），之后 pmd check 能验证"这份布局是不是这份文档的布局"。需要时再导出带标签的 PDF。

## 行业痛点 (Why)
PDF 把版式烤死、正文要靠抽取甚至 OCR 才能被程序读懂，改一个字要重排整页；HTML/Markdown 能回流体、程序友好，但没有确定的"页"，做不了发票、报表、合同这类必须固定分页的产物。于是同一份内容在"人看的版式"和"机器读的结构"之间被迫分裂成两条维护线，且没有任何机制能证明"这份 PDF 的版式确实来自这份源文件"。

## 旧范式 vs 新范式
- **旧做法**：排版即结果：LaTeX/Typst 编译出 PDF，PDF 是终点，版式信息（哪个词在哪）作为副作用被丢弃；要验证版式只能人眼看，或对 PDF 做 diff（二进制层面不可比）。
- **新做法**：排版即中间产物且可被文件自身持有：布局可记录（record）、可复算（layout）、可校验（check），校验粒度是逐字节。正文与版式不再是两条真源，而是同一文件的两个 section，且版式的正确性可以被程序判定。同时机器可读性来自正文顺序本身，不来自抽取管线——屏幕阅读器、搜索索引、填写表单的程序都直接读 body。

## 生产力影响 (How)
对 Agent 是硬收益：生成"能交付的文件"（发票、报表、合同、表单）不再需要走 HTML→无头浏览器→PDF 这条易碎链路，也不需要模型去猜排版——直接写 Markdown + 少量指令，由确定性布局器出页，并用 check 自证。人机协作面也因此统一：同一份文件既可被人用任意编辑器读，也可被程序读，还可被导出成打印店要的 PDF。

## 采用成本
当前成本偏高：参考实现 pmd-rs 尚无 release，必须 cargo build from git（含 spec submodule）；工具链仅 CLI（check/json/layout/record/pdf/svg/recalc/fill/compile），无成熟编辑器；字体需内嵌、PDF 的签名机制"尚未规定"；生态（Word/Google Docs 互操作）为零。学习成本集中在 style 子集与分页规则。

## 核心线索
- GitHub：https://github.com/portable-markdown/pmd-rs
- 来源：https://portablemarkdown.com/
- 发布时间：2026-12-12
