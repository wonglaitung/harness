# commontraces — Trace-Commoning（轨迹公共化）

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | 提出「取消订阅 ≠ 有效反制，公开轨迹才是」；把 coding-agent 轨迹立为 CC0 公共领域数据集 |
| 采用广度 | ☆☆☆/5 | 已有 claude-code / antigravity / Pi / Codex 多 Harness 轨迹入库，含 964 步长轨迹 |
| 时间新鲜 | ☆☆☆☆☆/5 | 2026-12-20 首发，HN 当日爆发 |
| 社区热度 | ☆☆☆☆☆/5 | HN 694 points（主贴）+ 490 points（commontraces.org） |
| **总体判断** | ✅ | **新范式** |

## 技术定义 (What)

commontraces 是一个众包的 coding-agent 轨迹库：用户用 CLI/TUI 上传自己的 agent 会话（含工具调用、步数、模型标识），在本地完成密钥与个人信息脱敏后，以 **CC0（公共领域）** 发布，任何人/组织可免费下载用于训练。

## 行业痛点 (Why)

闭源实验室通过自家产品每天看到海量真实会话，可自由挖掘为训练数据；**开源社区与开放权重实验室几乎没有这类真实会话**。这一「真实数据鸿沟」是闭源/开源差距的核心来源之一。

## 旧范式 vs 新范式

- **旧做法**：对封锁预训练用途表示愤怒 → 取消订阅（消费端抗议，不改变数据不对称）
- **新做法**：保留订阅 → 把轨迹公开化（**用对手的产品生产公共领域语料**）；配 `commontraces.org/skill.md`，由 Agent 自己建议哪些会话可分享

## 生产力影响 (How)

- 开源模型厂商首次获得「真实 coding agent 会话」来源，可训练 agentic 行为而非合成任务
- 隐私设计：**本地脱敏 + 可匿名发布（不存作者身份）+ 无需邮箱**，降低贡献门槛
- 关键细节：长轨迹（101 / 225 / 649 / 964 steps）被保留，这是合成数据难以伪造的部分

## 采用成本

极低：`curl install.sh | sh` 或 `uv tool install commontraces`，无邮箱注册，匿名可选。

## 采用案例

- claude-code · claude-opus-5-5 · 964 steps（PLAN.md 驱动改造）
- antigravity · gemini-4-neon-high · 225 steps（仓库克隆 + 跟随指令）
- claude-code · claude-opus-5-5 · 101 steps（Apple Silicon 安装器适配）

## 风险/局限

- 脱敏依靠本地规则，仍有泄露残余风险；并无法阻止某些 ToS 争议
- CC0 导致无法撤回，污染数据无法清除
- 数据分布偏向愿意公开的开发者 → 语料偏置
- 依赖「上传者众」的临界规模，目前是早期

## 核心线索

- 主站：https://commontraces.org/
- 开源：https://github.com/MonliH/commontraces
- 主张文：https://www.jonat.li/writing/share-your-traces
- 发布时间：2026-12-20
- 当前状态：刚爆发 / 活跃
