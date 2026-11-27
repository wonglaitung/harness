# academic-research-skills (ARS) — Claim-Faithfulness Gate（引用忠实度硬门禁）

## 技术定义 (What)
一套 Claude Code 技能管线（research → write → review → revise → finalize），其真正的范式创新不在「学术写作技能包」，而在把「引用是否真的支持该论断」变成可自动执行的阻塞式检查：每条引用自带定位锚（locator anchor），可选开启 `ARS_CLAIM_AUDIT=1` 审计通道去回源抓取被引文献、逐条判定论断是否被支持；不通过则以「格式化器终局硬门禁」直接拒绝输出。

## 行业痛点 (Why)
LLM 写论文已经在规模化制造「幻觉引用」与更隐蔽的「真引用支撑假论断」。Zhao et al. 审计 250 万篇论文的 1.11 亿条引用后保守估计 2025 年单年就有约 14.7 万条幻觉引用，且指出「用真实引用去支撑文献本身并未提出的论断」仍是未解难题。传统方案（人读一遍）无法随生成速度扩展。

## 旧范式 vs 新范式
- **旧做法**：引用检查 = 人工抽读 + 检测工具查「这篇文献是否存在」（existence check）。只要引用真实存在就算过关，无人验证「被引文献是否真的说了这句话」。
- **新做法**：把论断级忠实度（内部代号 L3）升为可门禁的交付物属性：v3.7.1 加 trust-chain frontmatter 记录来源溯源；v3.7.3 给每条引用加三层定位锚；v3.8 让审计通道回源核验，并新增五个 HIGH-WARN 拒绝类别（claim-not-supported / negative-constraint-violation / fabricated-reference / anchorless / constraint-violation-uncited），由格式化器终局硬门禁拦截。同时提供 FNR<0.15、FPR<0.10 的校准验收阈值与 25 条合成金标准。

## 生产力影响 (How)
把「引用可信度」从人类读者的一次性判断，转为可版本化、可回归测试的工程指标。作者仍保留决策权（每个阶段停下等确认），工具只承担查证与格式化的苦活；对任何需要产出可核查文本的场景（科研、尽调、合规报告）都可迁移。

## 采用成本
30 秒安装（`/plugin marketplace add` + `/plugin install`），CC BY-NC 4.0 许可证（商用受限）。审计通道需要模型调用额度与网络回源权限；校准器自带金标准但官方明确「尚无 live-judge 校准结果」。学习成本低，制度成本高（团队要接受「门禁拒绝输出」这件事）。

## 核心线索
- GitHub：https://github.com/Imbad0202/academic-research-skills
- 来源：https://github.com/Imbad0202/academic-research-skills
- 发布时间：2026-11-27
