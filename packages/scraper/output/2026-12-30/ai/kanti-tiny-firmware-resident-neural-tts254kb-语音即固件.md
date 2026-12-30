# Kanti Tiny — Firmware-Resident Neural TTS

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆☆/5 | 把神经语音合成重新定义为**固件级资产**：**254 KB (259,878 bytes) = 语音权重 189,893 B + 查表 2,417 B + 英语发音数据 35,376 B + 引擎代码**，纯 C99 编译为 WebAssembly，Apache-2.0。命名了新计量方式：**"byte manifest"**（可逐字节核对的语音文件账本，`kantiai.com/data/byte-manifest.json`） |
| 采用广度 | ☆/5 | 极早期，单人双人团队（"I do the visual design, my partner does the technical design"）；尚无第三方集成 |
| 时间新鲜 | ☆☆☆☆☆/5 | 首发 2026-12-30（Show HN 当日），距今 <1 周 |
| 社区热度 | ☆☆☆☆/5 | Show HN **215 points**（Count+ нагрет HN 主榜亦以 215 分出现，双榜命中），远超 50 门槛 |
| **总体判断** | ✅ | **新范式**（概念创新 + 时间新鲜 + 社区共鸣） |

## 技术定义 (What)
一个能在 **ESP32-C3（160 MHz，无 FPU 友好）** 上本地合成英语语音的神经 TTS。整个系统——权重、查表、发音词典、规则、引擎代码——合计 254 KB，纯 C99，同一份代码既编译为固件也编译为 WebAssembly 在浏览器里跑（"Once a voice has loaded you can go offline and keep using it"）。另附 Kanti Small 5.4 MB 大模型版本。

## 行业痛点 (Why)
- 神经 TTS 的默认假设是「服务端 / 手机 / GPU」：KittenTTS Nano 峰值内存 **455 MB**，比 Kanti 多 **108×**。
- 嵌入式语音长期被 eSpeak NG（0.83 MB，拼接式、机械音）与 Flite（3.51 MB）占据，**"麦克风旁边那颗 MCU 能说人话"** 一直是空缺。
- IoT/离线设备要么依赖云（隐私 + 联网），要么退回机器人音。

## 旧范式 vs 新范式
- **旧做法**：TTS 要么上云（延迟 + 隐私），要么用 0.8–3.5 MB 的拼接/规则合成器（音质差）；神经 TTS 视为「必须有内存预算」的模型。
- **新做法**：把神经 TTS 压进 **KB 级固件预算**并连同引擎一起交付（"neural speech **for firmware**"）；用**逐字节账本**的方式把「到底多小」变成可审计的公开数据，而不是营销数字。

## 生产力影响 (How)
- **ESP32-C3 实测**：合成 "Hello, I am Kanti."（3.8 s 音频）耗时 9.96 s——约 2.6× 实时比，作者坦诚披露。
- **ESP8266（更老芯片）**：1.6 s 音频需 42 s，作为对照诚实列出。
- 在 Apple M4 Mac 上**整进程峰值内存 1.6 MB**（eSpeak NG 3.4 MB / Flite 4.8 MB / Kitten Nano 455 MB）。
- 浏览器端**零联网**：模型在页面内跑，文本不出设备，加载后可离线。
- 对开发者的意义：语音交互可以进入**完全不联网、无 SoC 预算的硬件**；agent 的语音 I/O 不再绑定云。

## 采用成本
- 低成本：Apache-2.0，纯 C99，可自行移植到 ESP32-S3 级芯片。
- 局限：作者**未跑盲听测试**（"We haven't run any of these four voices through our blind listening test yet"）——音质尚无客观评分背书；24 kHz 单声道输出；主要面向英语。

## 采用案例
- **ESP32-C3 + LM386 功放 + 小喇叭**：片上生成，演示视频真实测速。
- **ESP8266 NodeMCU V2**：更老语音（16 kHz, 240,790 bytes）也跑通。
- **浏览器**：WebAssembly 同源实现，支持「朗读前先看它打算读哪些词、可手动改」的可读性设计（"Reading" + "Labels and units can be read more than one way"）。

## 风险/局限
- 实时比 2.6× 意味着不适合实时对话，只适合短句提示音/播报。
- 无第三方复现与盲听评测；团队仅两人，维护可持续性未知。
- 与更大的 Phonon（12–22 MB）等路线形成对照：KB 级 vs 十 MB 级是两条不同取舍。

## 核心线索
- 官网 / 演示: https://kantiai.com/（含 `data/byte-manifest.json`、`data/compare-clips.txt` 可核查账本）
- 首发来源: https://news.ycombinator.com/show (Show HN, 215 points, 2026-12-30)
- 发布时间: 2026-12-30
- 状态: 开源活跃（Apache-2.0）/ 极早期

## 为什么这是新范式
1. **概念创新**：把「神经 TTS」的规模单位从 MB/GB 改写成 **KB**，并把引擎代码与词典一并计入预算（反对只报权重的行业惯例），配可核查 byte manifest。
2. **时间新鲜**：首发 <1 周。
3. **社区共鸣**：Show HN 215 points。
4. 它给出了一条新路线名：**"Neural speech for firmware"** —— 语音成为固件常量，而非模型服务。
