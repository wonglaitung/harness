# AI-Discovered Cryptanalysis → Coordinated Migration Clock

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆☆/5 | 首次出现「前沿模型在**未发布测试阶段**发现互联网底层密码学数学弱点」并触发**政府协调披露**的完整闭环；同时提出「能力换迁移时钟」：把模型能力直接兑换成全行业 PQC 迁移截止日期 |
| 采用广度 | ☆☆☆☆☆/5 | Anthropic + OpenAI 联合声明（同框极罕见）、NSA 12-02 公告、CISA 联合声明、OpenSSH 已合并 composite ML-DSA-87 / ECDSA-p384 commit、MCU 侧 microtun 已落 FN-DSA-512 安全启动 |
| 时间新鲜 | ☆☆☆☆/5 | 2026-12-02（NSA）→ 12-05（联合声明）→ 12-06（Reuters：NSA 考虑限制 AI 密码学研究）；< 1 周 |
| 社区热度 | ☆☆☆☆☆/5 | HN 1222 分（本周最高之一），远超 100 分阈值 |
| **总体判断** | ✅ | **新范式（范式级）** |

## 技术定义 (What)

两家前沿实验室在**未发布模型**的测试中发现：支撑互联网的一批密码学算法存在**一直存在的数学弱点**（并非实现 bug）。发现后未按常规论文路径公开，而是先报美国政府，再由 NSA/CISA 统一节奏对外披露，并把「弱点已可被 AI 找到」这一事实直接转化为**加速迁移到 PQC 的官方呼吁**。两家公司同时把自身系统迁移从「数年之后」提前到 **2027 上半年**（关键系统更早）。

关键点：这些弱点**不影响 NIST 的 PQC 标准**——因为 PQC 依赖不同的数学原理。这正是范式所在：旧数学被 AI 削弱，新数学不受影响，于是「迁移」从工程排期问题变成安全性问题。

## 行业痛点 (Why)

旧范式下密码学迁移由「量子计算机何时到来」这类**远期、不可测量**的威胁驱动，因此企业可以无限期推迟（"harvest now, decrypt later" 只是口号）。而 AI 驱动下的密码分析进展是**当期、可测量、且不依赖任何尚未造出的硬件**——它把密码学风险从「未来的量子风险」改写成「当下的模型能力风险」，从而第一次给出了不可拖延的时间表。

## 旧范式 vs 新范式

- **旧做法**：迁移由量子时间表驱动 → 十年规划 → 「等 NIST 标准成熟再说」→ 弱点的公开路径是学术论文，披露由研究者个人节奏决定。
- **新做法**：迁移由**模型能力**驱动 → NSA/CISA 定节奏 + 厂商定截止日（2027H1）→ 披露由**政府协调**，方法、精确发现时间线**不公开**，同时对自家商业/内部模型加装防护，防止其被用于开发新攻击。

## 生产力影响 (How)

- 安全与基础设施团队：**PQC 迁移从「研究项」升级为「有截止日的合规项」**，2027H1 成为事实上的内部 deadline。
- 密码学/协议开发者：混合签名（composite）成为过渡期标准形态——OpenSSH 已合并 composite ML-DSA-87 + ECDSA-p384，说明「经典 + PQC 双签」是落地路径而非纯 PQC 替换。
- 模型团队：新增一类发布前评估维度——**密码学能力评估（cryptographic capability eval）**，且结果受限访问、不得进入公开 benchmark。

## 采用成本

- 迁移成本：极高（证书体系、HSM、固件、协议栈全链路）。这也是厂商把期限从「数年」提前时只承诺到 2027H1 的原因。
- 研究成本：AI 密码分析能力评估目前只有两家实验室 + 政府可做，外部无法复现——这是范式的一个结构性缺陷。

## 采用案例

- **OpenSSH**：已合并 composite ML-DSA-87 / ECDSA-p384 支持（HN 412 分），是「混合签名过渡」的最强落地证据。
- **microtun boot**：ESP32-C3/C5/C6 与 RP2350 Pico 2 上的 Rust 安全启动，签名算法直接选 **FN-DSA-512（预标准 FIPS 206 草案）**，说明 PQC 已下沉到 32 位 MCU。
- **Anthropic / OpenAI 自身**：内部系统迁移提前至 2027H1，关键系统更早。

## 风险/局限

- **不可复现性**：方法、精确时间线均不公开 → 外界无法验证「弱点是否真的如声明如此严重」，这与该领域一贯的「靠反复被攻破来建立信任」原则冲突（Goldwasser 的辩护正是针对此点）。
- **政策反噬**：Reuters 报道 NSA 正在权衡**限制 AI 驱动的密码学研究**——若落地，将直接抑制防御方研究，形成「防方受限、攻方不受限」的不对称。
- **范围边界**：明确**不涉及** NIST PQC 标准，也**不涉及** Anthropic 自家格密码论文（两件事被官方刻意切割，勿混淆）。
- 本条目本身存在**披露-验证缺口**：所有关于「弱点严重程度」的信息都来自厂商声明。

## 核心线索

- 联合声明：https://www.anthropic.com/news/joint-statement-cryptography （2026-12-05，HN 1222 分）
- NSA 公告：https://www.nsa.gov/Press-Room/Press-Releases-Statements/Press-Release-View/Article/4662430/
- CISA 联合声明：https://www.cisa.gov/news-events/news/joint-statement-recent-advances-cryptographic-and-cybersecurity-capabilities
- 政策反作用：https://www.reuters.com/world/us-nsa-weighing-restrictions-ai-powered-cryptography-work-2026-12-06/
- 落地证据：https://github.com/openssh/openssh-portable/commit/fc6f265302adcbf88c5b4273e9cc9f4e5f81ab94
- 当前状态：**活跃**，正在从「声明」走向「迁移执行」
