# AiSOC — Replayable Decision Ledger（可回放决策账本）

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | README 明确把「**replayable decision ledger for every agent step**」作为核心交付物——安全 Agent 的产品本体不是「告警结论」，而是**每一步 Agent 决策的、可回放重算的账本**。并叠加 alert fusion（告警融合）+ MITRE ATT&CK 调查 |
| 采用广度 | ☆☆/5 | 刚进入 GitHub trending（54 stars today），尚无公开第三方采纳 |
| 时间新鲜 | ☆☆☆☆☆/5 | 2026-12 上 trending，AIGC AGPL-3.0 新仓 |
| 社区热度 | ☆☆/5 | GitHub trending 当日 54 stars，未见 HN 讨论 |
| **总体判断** | ⚠️→✅ | **早期新范式（概念创新 + 时间新鲜）**——需持续观察采纳广度 |

## 技术定义 (What)

开源 AI 安全运营中心（SOC）。四条能力串联：

1. **Alert Fusion**：多源告警先融合去噪；
2. **LLM-agent Triage**：Agent 做分级与调查；
3. **MITRE ATT&CK Investigation**：按 ATT&CK 框架结构化推进调查；
4. **Replayable Decision Ledger**：**Agent 每一步决策留痕，可回放复算**。

关键部署主张：**self-hostable、无需任何 API key 即可运行**（可完全本地/离线），并**自带 MCP server**（供 Claude、Cursor、Continue 调用）。

## 行业痛点 (Why)

SOC 的 AI 化面临同一条卡点：LLM-Agent 给出「这是真告警/误报」的结论，但**审计者无法验证它是怎么得出这个结论的**。安全运营是强合规场景，不可复算的推理在合规上等同于黑箱。此外，接 Agent 就要接 API key，等于把最敏感的告警数据交给外部。

## 旧范式 vs 新范式

- **旧做法**：Agent 输出一句 triage 结论 + 一段自然语言理由，合规审计只能「相信」；告警数据出境换能力。
- **新做法**：Agent 输出一张**可回放决策账本**，每一步可重算；无需 API key 自托管运行；能力以 MCP server 形式被别的 Harness 复用。

## 生产力影响 (How)

- 把「AI 能不能用」的合规争辩，换成「账本能不能复算」的可验证问题。
- 无 API key 自托管 → 敏感告警不离场，解除采购最大反对理由。
- 自带 MCP server → 同一套能力可被 Claude / Cursor / Continue 作为工具直接消费，免二次集成。

## 采用成本

- AGPL-3.0：**会影响再分发/商业闭源集成**，商业产品需评估许可边界。
- 需自备部署与告警源对接（self-hostable 的另一面是运维自担）。

## 风险/局限

- 采纳广度为零，尚无外部复现其无 API key 模式的独立验证。
- 「可回放」的深度未在描述中界定（回放到哪一层：prompt？工具调用？还是完整状态？）。
- 与既有 SIEM/SOAR 的关系（替代还是叠层）未说明。

## 核心线索

- GitHub：https://github.com/beenuar/AiSOC
- 首发来源：GitHub Trending（python, daily, 2026-12-17）
- 发布时间：2026-12（首次进入 trending）
- 当前状态：试验中 / 早期
