# Negative Design Spec / Slop Denylist-as-Skill

## 技术定义 (What)
把「界面设计规范」从「应该长什么样」正着写，改成「禁止长什么样」的反向清单（banned-patterns.md），并要求 agent 在改动前后给出三档裁定：PASS / REVISE / ESCALATE。规范化对象不是组件库，而是一份可跨 Harness 安装的审查协议。

## 行业痛点 (Why)
编码 Agent 生成的前端高度同质化（玻璃拟态、渐变光晕、超大圆角卡片、内部仪表盘里的 Hero 区、假指标网格），人类每次都要重复同一批口头修正；而正向设计规范太宽泛，Agent 无法据此判定「这次改到位了没有」。

## 旧范式 vs 新范式
- **旧做法**：正向设计系统（Design Tokens / 组件库）+ 人类逐次口头返工；质量判断依赖人类肉眼看截图。
- **新做法**：反向禁清单 + 三档裁定 + 视口证据（1280×800 / 390×820 同数据双版本对比）。禁止项可枚举、可校验，因此质量门可以从「人类审美」下沉为「Agent 自检」。仓库自带 references/banned-patterns.md、colour-palettes.md、stack-recipes.md，以及 examples/review-checklist.md 作为验收件。

## 生产力影响 (How)
把「再改一版」的往返成本前置消解。作者给的可验证效果：同一个 8 条 release 队列，初稿在 1280×800 下只能显示 3 张完整卡片、目标条目排第 5 看不到；改版后 8 行全部可见且状态/负责人/阻塞原因对齐。等于把一个 task（找到被阻塞的 release 及其 owner）从「需要滚动+推断」变成「一眼可读」。

## 采用成本
极低。一条 npx skills 命令或 openclaw skills install；无依赖、无 API Key、框架无关（React/Next/Vue/Svelte/Tailwind/shadcn/纯 HTML 皆可）。学习成本 = 读一份 SKILL.md 与一份 checklist。

## 核心线索
- GitHub：https://github.com/LeoStehlik/no-slop-ui
- 来源：https://no-slop-ui.dev/
- 发布时间：2026-12-14
