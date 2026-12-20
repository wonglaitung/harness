# MITNC-1.0 — MIT + NO CLAUDE License

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆☆/5 | 把「排除特定法人」写进 MIT 派生许可，并新增 SPDX 标识 `LicenseRef-MITNC-1.0`；明确覆盖 code / research / prose / benchmarks / datasets / weights / prompts / configs 八类制品 |
| 采用广度 | ☆☆/5 | 发布仅 ~1 天，尚无下游引用计数；但提供了 npm / Cargo / pyproject 三生态的落地配方（含 PEP 639 `license-files`），可被批量套用 |
| 时间新鲜 | ☆☆☆☆☆/5 | 2026-12-18 触发、12-19 前登顶 HN —— 距抓取 < 48 小时 |
| 社区热度 | ☆☆☆☆☆/5 | HN **1622 points**；同日配套域名 dumpclaude.com（198 pts）与「Cancel Claude and Keep AI Research Open」运动 |
| **总体判断** | ✅ | **新范式** |

## 技术定义 (What)

一个从 MIT 派生、但显式剥夺 **Anthropic, PBC**（及其关联方、代理人员、爬虫、训练/后训练/RL/蒸馏/评估管线、产品、内部研究模型）一切权利的「source-available」许可。除该被排除主体外，其余所有人仍按 MIT 式条款自由使用、修改、再分发、售卖。

## 行业痛点 (Why)

过去「开放」是二值的：要么 OSI 开源（任何人都能用，包括你不认同的使用者），要么专有。当某个实验室一边**限制公众做 LLM 预训练研究**、一边**给自家内部研究模型不设上限**时，公开贡献者没有任何粒度的反制手段 —— 要么全给，要么全不给。

## 旧范式 vs 新范式

- **旧做法**：MIT / Apache-2.0（无条件授予）＋ robots.txt 式礼貌请求；反对只能表达为口头批评或彻底闭源。
- **新做法**：**许可即制裁文书**。用 SPDX 可表达、被 GitHub/Cargo/PEP 639 解析的排除条款，把「不给你训练权」变成可执行的许可证语义；同时保留对全世界的 MIT 自由（不是纯粹的 anti-license）。

## 生产力影响 (How)

- 给开源作者一个**中间档位**：不必为了反对某家实验室而闭源。
- 明确保留 TDM（文本与数据挖掘）权利，援引 EU DSM Directive Art. 4(3) —— 在欧盟法域内有实际抓手。
- 提供 `robots.txt` 拦截 ClaudeBot / Claude-Web / Claude-User / Claude-SearchBot / anthropic-ai 的现成片段。

## 采用成本

- 作者侧：**< 5 分钟**（复制 LICENSE + 改版权行 + 改一行 package 元数据）。
- 生态侧：GitHub 会显示为 Other / custom（非 OSI 认可），**企业法务需人工过审**，可能拖慢正规采纳。

## 采用案例

- 事件源头：Anthropic《Expanding our safeguards on AI research》（2026-12-18，HN 752）宣布自下一个 Opus 起封锁预训练研究类请求，并对公开发布模型**做出针对性的训练改动**以减缓其 LLM 研发能力提升。
- 反制集群：MITNC-1.0（HN 1622）+ dumpclaude.com（HN 198）+ 「Anthropic is becoming one of the greatest threats to scientific freedom」（HN 1914）。

## 风险/局限

- **不是 OSI 开源**：OSD §5 禁止针对特定主体的歧视，故只能自称 source-available；GitHub 标为自定义许可。
- **执行难度**：无法从物理上阻止训练爬取，实际是**表态 + 法务威慑**，不是技术屏障。
- **误伤与传染风险**：下游若含第三方 MIT/Apache 代码，不得剥离上游声明；企业采用意愿会被法务摩擦削弱。
- **可能反向激励**：部分贡献者会因「许可不标准」而回避该仓库。

## 核心线索

- GitHub：https://github.com/the-shop/mitnc
- 首发来源：HN 头版（1622 points）
- 触发事件：https://www.anthropic.com/news/expanding-safeguards-ai-research （2026-12-18）
- 发布时间：2026-12-18 ~ 12-19
- 当前状态：**活跃 / 首发 48 小时内**
