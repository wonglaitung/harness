# Post-AI Cryptography Regime（AI 发现密码学弱点 → 后量子迁移被政治-技术联合压缩）

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | "post-AI standards" 由 Cloudflare CEO Matthew Prince 独立命名（原话「…maybe more appropriately called post-AI…standards」）；弱点的**发现主体**从密码学家变成未发布的 AI 模型，这是新类别 |
| 采用广度 | ☆☆☆☆☆/5 | NSA(12-02) + CISA + Anthropic/OpenAI/Google/Amazon/Cloudflare 同日协同声明；Chrome 定 2027-03-15 起 distrust P-256 CA keys；Let's Encrypt 2027-02 提供 ML-DSA Merkle Tree Certificates；OpenSSH 默认密钥类型切 NISTP384 |
| 时间新鲜 | ☆☆☆☆☆/5 | 2026-12-02 政府公告 → 12-05 联合声明，3 天内全行业级联 |
| 社区热度 | ☆☆☆☆☆/5 | HN 938 分；Filippo Vorsalda / Bruce Schneier / Steven Bellovin / Nadim Kobeissi 各自独立长文 |
| **总体判断** | ✅ | **新范式** |

## 技术定义 (What)

Anthropic 与 OpenAI 在测试**未发布模型**时，各自独立发现了互联网在用密码学中的弱点 — 弱点位于底层数学、一直存在（非量子威胁、不影响 NIST 后量子标准）。两家已上报美国政府并接受披露节奏协调，同时把自身系统迁移时间表从「几年后」硬拉到 **2027 上半年**，关键系统更早。据多方二手信息，被点名的曲线是 **P-256**（匿名源另称 Curve25519），实际安全强度可能远低于假定的 128 bit。

## 行业痛点 (Why)

密码学的信任建立在「经受反复攻击尝试」上 — 但人类的攻击尝试吞吐是有限的。AI 把这个吞吐提升一个数量级，而现有披露机制（谁先说、说什么、何时说）没有为「发现者是 AI」这一情形设计。同时，迁移周期以十年计的行业，被压缩到 15 个月。

## 旧范式 vs 新范式

- **旧做法**：密码学弱点由专业密码学家经年研究 → 发论文 → 标准机构更新 → 组织用十年迁移；驱动力是「量子计算机将来会来」。
- **新做法**：AI 实验室在模型发布前的红队测试中**意外撞见**已部署密码学的数学缺陷 → 私下上报政府 → 政府统一协调披露窗口 → 政治-技术联合把迁移时限压到 2027H1。驱动力从「量子」变成「AI」。

## 生产力影响 (How)

任何跑 TLS / 签名 / 证书链的团队被迫在 2027 前盘点 P-256/Curve25519 依赖并切换（P-384 / RSA-3072 / ML-DSA）。对 AI 团队，`cryptographic capability eval` 从「有趣的 benchmark」升级为**发布前置安全门**。

## 采用成本

高。全量密钥/证书盘点 + CA 信任链改造 + 客户端兼容矩阵；存在硬期限（Chrome 2027-03-15）。

## 采用案例

- **Cloudflare / Chrome**：Chrome 宣布 2027-03-15 起不再信任 P-256 CA 密钥，鼓励站点替换自有 P-256 密钥。
- **Let's Encrypt**：客户端默认推荐 P-384 与 RSA-3072，目标 2027 年 2 月提供 ML-DSA 证书。
- **Anthropic / OpenAI**：自家系统迁移提前至 2027H1，并收紧对最capable模型的访问。

## 风险/局限

- **具体数学缺陷未公开**，无法自证影响范围 — 恐慌可能超出实际威胁（Bruce Schneier 的「little-b break vs big-B Break」之分）。
- **研究自审风险**：OpenAI 据报要求研究员不要用内部模型攻 factoring / discrete log / lattice / SAT；Anthropic 不公布方法与发现时间线。历史上（1980s NSA 预审查、1990s 加密即军火）这类「临时pause」很少自然结束。
- 对本情报体系的含义：**「密码学安全」这个长期假设不能再作为基础设施层的默认背景**。

## 核心线索

- GitHub：无（研究未开源）
- 首发来源：https://www.anthropic.com/news/joint-statement-cryptography （2026-12-05）
- 政府原文：NSA 2026-12-02 公告 / CISA 联合声明
- 时间线梳理：https://www.int08h.com/post/how-cooked-are-your-keys/
- 发布时间：2026-12-02 ~ 12-05
- 当前状态：活跃（迁移进行中，2027H1 硬期限）
