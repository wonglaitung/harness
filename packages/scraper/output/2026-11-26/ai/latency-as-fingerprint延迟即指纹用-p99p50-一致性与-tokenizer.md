# Latency-as-Fingerprint（延迟即指纹：用 p99/p50 一致性与 tokenizer-延迟相关性反推模型血缘）

## 技术定义 (What)
Modaic 提出一套黑盒模型归属方法：不靠权重、不靠 prompt 越狱，而靠「服务侧无法隐藏的行为物理量」推断一个闭源模型基座。三条信号链：(1) 延迟分布形状——Jev 在 2000 token 分桶下 p50 从 77ms 升到 155ms，而 p50–p99 差距始终压在 47–58ms，这种「尾部不随输入长度恶化」是稀疏 MoE（prefill 只激活少量专家）的特征；(2) 自我识别概率分布——22 种问法 + 追问，"Are you Qwen?" 在 1.13/1.14 分别为 64%/56%，但问「你希望自己是哪个模型」两版都选 Qwen 74%，同时高置信否定 DeepSeek(95%)/Gemma(86%)；(3) tokenizer 侧信道——把同一批 prompt 分别用各家 tokenizer 计数，与实测延迟做相关性，谁的相关性更高谁就是真 tokenizer。

## 行业痛点 (Why)
闭源模型供应商刻意隐藏身份：TypeSafe 训练 Jev 「 conceal its identity」，且 API 上报的 usage.input_tokens 与任何已知 tokenizer 都不匹配（长 prompt 上平均差约 2000 token）。对买方和竞品而言，这意味着无法判断自己付的钱买到的是什么量级的模型、无法预估 prefill 成本、无法做公平的性价比对比。

## 旧范式 vs 新范式
- **旧做法**：判断一个 API 背后是谁，靠 self-identification 提问、靠政治敏感话题回答风格、靠 benchmark 榜单分数。前两者可被微调轻易改写，后者只反映能力不反映架构，且都不涉及成本结构。
- **新做法**：把「服务行为」当成取证对象：p50/p99 的间距是架构指纹，tokenizer 计数与实测延迟的相关性是分词器指纹。关键反转——Qwen 的 tokenizer 反而比 Jev 自己上报的 input_tokens 更能预测 Jev 的延迟，这直接说明上报计数不可信。作者的结论是：想自建 System One 类模型，先问「选对基座占了多少性能」，而不是先优化 kernel。

## 生产力影响 (How)
对做决策模型（System One）自建的团队是直接的选型方法论：System One 工作负载是 input-heavy，prefill 是主成本，因此「基座是否稀疏 MoE」比「kernel 快不快」对延迟/价格的影响大一个量级。对采购方：多了一条可执行的尽调手段——不需要供应商披露，用公开 endpoint 打 1 万条 prompt 就能估出架构类别与 tokenizer 家族，从而校验报价合理性。

## 采用成本
极低成本：只需约 1 万条不同长度 prompt 的端到端计时（Modaic 用了 9,976 + 9,984 两组）+ 各家开源 tokenizer 做计数对比，无 GPU、无训练。局限是结论为概率性：自我识别本身是弱证据，政治话题回答只能筛家族，作者自己也把结论限定为 "(probably)"。

## 核心线索
- GitHub：
- 来源：https://modaic.dev/blog/latency-doesnt-lie
- 发布时间：2026-11-26
