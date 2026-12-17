# Gemini Live Duplex 1 — Shared Conversational Floor（共享话语权）+ LiveAV-Bench（实时音视频全双工基准）

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆☆/5 | 两条新命名：① **sharing the conversational floor**——模型可以在你说话时插话、可以用 "mm-hmm" 主动聆听，且**自己说话时仍持续看**；② **LiveAV-Bench**——把「说话时还在看」立为可测维度（现存全双工基准几乎只测音频） |
| 采用广度 | ☆☆☆/5 | 通过 Live Interactions API / AI Studio 开放；Gemini Live 1 已落到 Gemini app 移动端；Artificial Analysis STS 指数 #1（Duplex）/ #3（Live 1）；Hume Real World VoiceEQ 榜首 |
| 时间新鲜 | ☆☆☆☆☆/5 | 2026-12-16 发布 |
| 社区热度 | ☆☆☆/5 | HN 230 points |
| **总体判断** | ✅ | **新范式（概念创新 + 时间新鲜 + 社区共鸣 3 维度）** |

## 技术定义 (What)

把实时对话从**轮流制（turn-taking）**改成**共享话语权（shared floor）**。Gemini Live Duplex 1 把「你的音频 + 你的实时视频 + 模型自己的语音」编成**三条并行连续流**，而不是串行轮流：

- **主动聆听**：你说话时持续给 "mm-hmm" / "right" / 短笑等 cue；
- **双向打断**：模型也**可以主动插话**（纠错、辩论中反驳、头脑风暴时即时批评）；
- **说话时仍在看**：视频流不因模型开口而暂停——"keeps watching even while it speaks"。

由此派生的第四个概念：**LiveAV-Bench**，把实时音频+实时视频联合评估，测「边播视频边保持轮流与打断」「实时视觉问答」「场景切换下的视觉幻觉」。

## 行业痛点 (Why)

- 即便 fast STT/TTS，语音 AI 仍是刚性的「我说完 → 你回答」；用户一声「yeah」就把模型打断并强制暂停——**人类协作的杂乱、半成形、重叠被算法抹平**；
- 全双工基准几乎都在**孤立音频**下测量，直播视频下的轮流失败是**未被度量的黑区**；
- 长多轮语音会话的缓存成本高。

## 旧范式 vs 新范式

- **旧做法**：VAD 门控 → 用户说完 → 模型生成 → 模型说完 → 用户再说。轮次是互斥资源；看与说互斥。
- **新做法**：三流并行、话语权共享、模型可主动插话；评估维度扩展到 LiveAV-Bench；两模型支持 implicit context caching（缓存输入 token 95% 折扣）以压低长会话成本。

## 生产力影响 (How)

- 语音 Agent 从「问答管道」变成**同场协作者**：可以在你想到一半时纠正方向，而不是等你讲完；
- Tau-Bench 3.0 Voice 任务完成率 79.2% → **88.0%**（Live 1），同时"边推理边叙述"不再重复 "Let me look that up for you"；
- 95% 缓存折扣直接把长时语音 Agent 的单位经济学改写。

## 采用成本

统一走 AI Studio + Live Interactions API；Duplex 主要优化英语（2000+ voices），Live 1 覆盖 70+ 语言 2000+ voices。可即刻试用。

## 采用案例 / 实测证据

- **Full-Duplex-Bench v1.5**（打断 / 聆听 cue / 背景语音 / 旁支对话四任务）：Duplex 1 均分 **88.4%**，领先。
- **Wiz Red Agent / Chrome CodeMender / Mandiant**（同批次安全侧发布）证明「同时看与说」的可迁移性是渐进路线，而非单点 demo。
- 演示：实时猜谜游戏中，Duplex 1 边说话边看手绘海盗船成形并实时更新猜测。

## 风险/局限

- 主动聆听 cue 可能**无意中肯定有害内容**（官方明确称已调整安全评估）；
- 连续音视频流需要实时监控式护栏；
- 每路音频 stream 带不可感知 SynthID 水印（可检测性由厂商保证，非可验证承诺）；
- 三条并行流意味着**上行带宽与麦克风持续开启**，隐私边界从「按键说话」退化为「持续在场」。

## 核心线索

- 官方博客：https://blog.google/innovation-and-ai/models-and-research/gemini-models/gemini-live-duplex-1/
- LiveAV-Bench 论文：https://storage.googleapis.com/gweb-uniblog-publish-prod/documents/liveav-bench__evaluating_real-time_audio-visual_full-duplex_assistants.pdf
- 发布时间：2026-12-16
- 当前状态：活跃（AI Studio 可试，Live 1 已在 Gemini app 上线）
