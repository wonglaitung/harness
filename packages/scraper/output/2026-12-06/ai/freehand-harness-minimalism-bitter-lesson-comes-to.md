# Freehand — Harness Minimalism (Bitter Lesson Comes to Agent Harnesses)

## 技术定义 (What)
Freehand 是微软提出的极简 Agent Harness 范式：只给模型三样东西——约 200 词、仅描述运行时的说明性 prompt（无工作流、无行为规则、无运行时提醒）、单一 bash 接口（超时由模型自己设定）、以及可被模型自己用 bash 编辑的对话历史文件（自管理上下文，无固定阈值压缩）。其余一切决策（策略、工具、记忆保留）全部交还模型。

## 行业痛点 (Why)
主流 harness（Codex、Claude Code、Gemini CLI、OpenCode、Pi、DeepSeek Harness）在模型看到任务之前就替它做完了大量决策：prompt 规定怎么下手、20+ 预设工具与超时规定怎么行动、固定阈值压缩规定记住什么。对弱模型这些预设是拐杖，对前沿模型它们变成牢笼——harness 的「经验封装」正在系统性地压制模型能力。

## 旧范式 vs 新范式
- **旧做法**：Harness-as-Knowledge：把人类对「好流程」的理解编码进 harness——详尽 prompt 模板、预设工具套件、静态超时、自动压缩阈值。harness 越厚越显得工程成熟，且各家厂商把自家 harness 当作护城河。
- **新做法**：Harness-as-Meter：harness 只保留三个不可再减的原语——shell（行动能力）、可编辑记忆（上下文主权）、meter（成本/时间可见性）。harness 的价值从「替模型做决定」转为「让模型能自己决定并承担后果」。核心判据反转：随着模型变强，最好的 harness 是「做决定最少」的那个。

## 生产力影响 (How)
在 5 个领域 × 3 个前沿模型族共 11 个设置中，Freehand 全部拿到最高分且成本最低：平均高于各模型一方 harness 5.1 分、成本低 49%，并在受控同题重跑中比其它 harness 快 17–62%。同时它打败 OpenCode、Pi、DeepSeek Harness，以及一个「仍然固定工作流和超时」的 bash-only harness——说明关键不在于「工具少」，而在于「是否把决策权留给模型」。关键反转：在三个较弱模型上，一方 harness 反而领先 Freehand 5.1–6.7 分。这意味着 harness 的厚度必须与模型能力挂钩，而不是单调追求精简。

## 采用成本
学习成本低但思维方式转换成本高：只需一个 shell 和一段 200 词说明，无需学习工具 schema。真正的成本是放弃工程安全感——没有预设工具白名单意味着安全边界与可观测性必须由外部（沙箱、meter）而非 prompt 规则提供；同时必须自建评测以确认「自家模型是否已经强到能脱离拐杖」。

## 核心线索
- GitHub：https://microsoft.github.io/FreeHand/
- 来源：https://microsoft.github.io/FreeHand/
- 发布时间：2026-12-06
