# Text-in-Text-out Brain + Thin Voice Shell（瘦声壳：语音是 Agent 外围的两层，本体只见文本）

## 技术定义 (What)
IBM Research 用 CUGA 搭印地语农业语音助手时提出并验证的一条架构约束：Agent harness 本体是「文本进、文本出的大脑」，语音只是它外面的两层薄壳 —— audio → STT → knowledge.search → CUGA（产出有据可答）→ TTS → audio。因为 Agent 永远只见文本，所以可以先用纯文本构建和测试，再加「耳朵和嘴」；换语音供应商（Sarvam 云 API 直接在浏览器调用 / 开源 SraVaani + Svara 自托管）不需要动 Agent 一行代码。

## 行业痛点 (Why)
多语言语音 Agent 的失败几乎从不发生在「语音」上。真正的坑是跨语检索：印地语提问要去命中英文手册段落，而默认 embedding 模型是纯英文的，于是把印地语编码成几乎无意义的向量——向量检索照样返回 5 段，但全是错的；模型被正确地要求「只依据给定材料回答」，于是礼貌地说「手册没有覆盖这个」。每一层行为都正确，既无报错也无告警，是一种静默失败。

## 旧范式 vs 新范式
- **旧做法**：旧做法：把语音当成 Agent 的核心能力，用端到端语音模型或把 ASR/TTS 深度耦合进 agent loop，导致每换一个语音供应商就要重写 agent，测试也必须等到有音频才能跑；多语言则靠把文档翻译成每种目标语言（N 份语料 N 套索引），或者只调 prompt 而不查检索质量。
- **新做法**：新做法：语音降级为可替换的外围（两层薄壳），Agent 内核严格文本化，因此可文本先行开发与测试、可自由替换 STT/TTS、可把 API key 留在浏览器端（Sarvam 直连，服务端只见文本）。跨语问题不用翻译语料解决，而是把 embedding 换成多语模型（intfloat/multilingual-e5-large），让同一语义落进同一空间——一份英文文档服务所有语言。配套三条工程纪律：为「耳朵」而写（禁用 Markdown/项目符号/引用标记/括号内翻译，并用轻量 formatter 兜底）；护栏要便宜（简单输入检查 + 让模型以 OFF_TOPIC 开头，避免第二次 LLM 调用拖慢语音路径）；每题一个独立会话线程，防止语言与上下文串味。

## 生产力影响 (How)
给出了一条可立即执行的验收顺序：在调任何 prompt 之前，先用非英语问 Agent 一个问题，检查它是否检索到正确页面——这一条检查能把最难发现的静默失败提前暴露，而代价接近零。架构上把「语音可换、模型可换、嵌入可换」三件事解耦，使同一套 Agent 能同时覆盖云端快部署与本地数据主权两种交付模式（作者把它接到 IBM Bharat Core 的语境即是此意）。对做区域语言/低识字率用户产品的团队，这是从零到可演示的最短路径。

## 采用成本
极低。CUGA 为 Apache-2.0 开源 harness（github.com/cuga-project/cuga-agent），HF Space 上有可直接试玩的 CUGA Apps 与 Policy Playground，官方另有从空文件夹起步的分步教程。唯一需要动脑的是把多语 embedding 接进 CUGA 需一个小 workaround（教程中给出）；自托管语音则需自行部署 SraVaani（STT）与 Svara（TTS）。

## 核心线索
- GitHub：https://github.com/cuga-project/cuga-agent
- 来源：https://huggingface.co/blog/ibm-research/an-indic-voice-agent-with-cuga
- 发布时间：2026-11-26
