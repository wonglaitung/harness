# Songe — Idle-Compute Self-Distillation

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | 提出 "Dream" 作为一等公民（Quick Dream = 改指令，Deep Dream = 训权重），并把「Agent 空闲时刻」用作训练调度信号；on-policy distillation + judge-gated 发布 + 版本回滚三件套组合为一个新原语 |
| 采用广度 | ☆☆/5 | 2026-11 发布，尚无第三方集成引用；但刻意兼容 LM Studio / vLLM / Ollama / llama.cpp / mlx-lm 五种后端，扩散路径已铺好 |
| 时间新鲜 | ☆☆☆☆/5 | 2026-11-24 前后登上 HN（205 points），首发 < 1 个月 |
| 社区热度 | ☆☆☆/5 | HN 205 points；有 Discord 与公开 testing board，社区尚在早期 |
| **总体判断** | ✅ | **新范式（早期）** |

## 技术定义 (What)

Songe 在 `127.0.0.1:7613` 做本地代理，串联「你的 Agent ⟷ 你的模型服务」，旁路记录三类教学时刻：你明确说出的规则、你的纠正与重试、工具报错。空闲时启动一次 "Dream"：

1. **Read** — 从对话里提取教训（只取被纠正的时刻，不用你的原始对话做训练数据）
2. **Practice** — 让模型用你 Agent 的真实工具，为每条教训生成短练习场景
3. **Train** — 原模型看过教训 = 教师；加小 adapter、只看场景 = 学生（on-policy distillation）；并 rehearse 旧技能防遗忘
4. **Check** — 在你当初产生反应的那些时刻让新旧版本各答一遍，由 judge 判定
5. **Promote** — 只有「明显更好 + 没改变原本对的 + 输出健康」才启用，否则保留旧版

## 行业痛点 (Why)

本地/私有模型的「个性化」目前是个死结：要贴合你的代码库和工具习惯，就得微调；要微调，就得把敏感轨迹外传或自建训练栈。结果是绝大多数人永远停留在「写更长的 system prompt」。

## 旧范式 vs 新范式

- **旧做法**：system prompt 越堆越长 → 攒数据 → 找 GPU → 离线 SFT → 手动评估 → 不敢上线（怕变傻）
- **新做法**：Agent 侧被动采集 → 空闲时自蒸馏 → judge 对比闸门 → 灰度替换 → 一键回滚。训练变成常驻后台状态，而非一次性项目

## 生产力影响 (How)

把「同一个工具报错连续犯 5 次」和「同样的输出格式被纠正 5 次」这类高频小损耗，转化为几天内自动消失的权重内化。对长期跑本地 Agent 的团队，这相当于免维护的领域适配层。

## 采用成本

- 时间：初始化 1 分钟；Quick Dream 数分钟；Deep Dream 1 小时+（在你离开时跑）
- 硬件：Apple Silicon / NVIDIA / AMD；无 GPU 可录制不训练
- 金钱：0（Apache-2.0，无账号、无遥测、无云端）
- 学习曲线：极低，`songe init` 会列出将要改动的一切并询问一次

## 采用案例

- 官方 demo：opencode + LM Studio + granite-4.2-3b-MLX-4bit，自动接管默认模型并开启 auto-dream
- 官方 demo：pi + vLLM(Linux) 端到端验证通过

## 风险/局限

- **判据依赖 judge**：新版本「更好」由自动 judge 决定，若 judge 与你的真实偏好有偏差，会朝错误方向演化
- **样本稀疏**：早期对话量少时，练习场景可能过拟合到个别案例
- **不跑你的工具**：设计上 Songe 永不执行工具（安全），但也意味着练习场景的保真度依赖模型自造
- **能力边界**：`songe forget` 删对话但保留已学版本；真正的「遗忘」需回滚
- **仅本地模型**：对云端 API 模型无效

## 核心线索

- GitHub：https://github.com/sous-labs/songe
- 官网：https://souslabs.ai
- 设计文档：仓库内 DESIGN.md
- 首发来源：Hacker News 首页（205 points）
- 发布时间：2026-11（HN 榜单 2026-11-24 前后）
- 当前状态：活跃（Apache-2.0，v1 早期）
