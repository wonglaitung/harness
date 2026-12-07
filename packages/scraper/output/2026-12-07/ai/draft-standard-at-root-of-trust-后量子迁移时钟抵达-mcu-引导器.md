# Draft-Standard-at-Root-of-Trust（草案标准即信任根）

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | 首次把「后量子迁移」下沉到 **$5 MCU 的安全启动信任根**，且采用**未定稿**的 FIPS 206 草案签名（FN-DSA-512）；关键设计取舍是保留 MCUboot on-flash 格式、把签名抽成独立签名器 —— 迁移单位从「引导器」变成「签名」 |
| 采用广度 | ☆☆/5 | 目前是独立 prototype，作者明示「not affiliated with MCUboot」、需先读 THREAT-MODEL；但上游生态位真实（MCUboot 是嵌入式 OTA 事实标准），且与 NSA 12-02 迁移呼吁、OpenSSH composite ML-DSA 提交同向 |
| 时间新鲜 | ☆☆☆☆☆/5 | 2026-12 上 Show HN（91 points），与 NSA/CISA 迁移呼吁（12-02）同周，< 1 周 |
| 社区热度 | ☆☆/5 | Show HN 91 分（阈值 50），未破百；讨论规模小，热度主要来自密码学迁移大叙事的外溢 |
| **总体判断** | ⚠️ | **观察中**：概念方向正确且时机极准，但仍是单人 prototype + 非开源许可，尚未被任何设备厂或 MCUboot 上游引用 |

## 技术定义 (What)

microtun boot 是一个 Rust 写的安全启动引导器，格式复用 MCUboot（image header / TLVs / trailer），但**只接受后量子签名 FN-DSA-512 over SHA-256**（FIPS 206 草案、pre-standard）。每次启动先验证应用镜像再跳转，支持 swap-using-scratch（test/permanent、revert、掉电续传）、overwrite-only、direct-XIP 等升级策略，并有降级防护、最低版本、硬件安全计数器（防回滚）与 imgtool 的 `--vid`/`--cid` 策略面。签名统一走独立 CLI `microtun-signer`，镜像加密/压缩一律拒绝（缩小攻击面）。

## 行业痛点 (Why)

AI 辅助的密码分析正在压缩既有公钥体系的「可信期」。迁移压力不会只停在服务端：任何能 OTA 的联网设备，固件都必须重签。但传统嵌入式安全启动把签名算法硬编码进引导器 —— 换算法＝重做整条固件供应链；而「等标准定稿」在政府已给出迁移倒计时的语境下等于裸奔。

## 旧范式 vs 新范式

- **旧做法**：等 NIST 定稿 → 等芯片厂/上游排期 → 设备厂跟进。签名算法是引导器内部实现细节，迁移是一次多年一遇的版本断层。
- **新做法**：把草案标准当**迁移保险**。标准化容器不变 + 可插拔签名后端，让信任根在格式不动的前提下换算法；迁移单位从「重写引导器」降为「重签镜像」，并可在 QEMU 上把完整启动链跑进 CI。

## 生产力影响 (How)

- 固件团队：PQC 迁移评估从「等上游」压缩到一次 fork 级集成。
- 供应链：签名抽成独立 CLI/服务，密钥管理与镜像构建解耦。
- 行业层：真正的产出是这个**示范**——「信任根必须可迁移」应当被写进下一代 MCU 安全启动规格，并与迁移时钟同步设计。

## 采用成本

- 工具链：Rust 1.95+、imgtool、microtun-signer 0.18+。
- 固件侧：FN-DSA-512 的签名/公钥体积与验签开销显著高于 Ed25519，需重新核算 flash 分区与启动时延预算。
- 板级覆盖有限：ESP32-C3/C5/C6、RP2350 Pico 2/2W、QEMU（仅测试）。
- **许可证硬约束**：PolyForm Noncommercial 1.0.0（源码可见但**非开源**）+ 单独商业授权；贡献需 Individual/Entity CLA。产品化前必须先谈商业许可。

## 采用案例

- 目前无公开生产采用；QEMU board 提供无硬件全链路回归，适合先做「可迁移性」可行性验证（PoC 级）。
- 可与 #1 情报（AI 发现密码学弱点 → 政府协调迁移时钟）配对阅读：这是该时钟在**固件层**的第一个可运行落点。

## 风险/局限

- 单人 prototype，作者自述需先读 SECURITY.md / THREAT-MODEL.md 才能用于产品。
- 绑定**草案**标准：FIPS 206 若在定稿时改动参数或编码，镜像与签名需整体重签——这本身就是「草案标准」的固有风险。
- 非开源许可会显著抑制设备厂采用，短期内难以形成「采用广度」证据。
- 仅覆盖启动链验签，不含运行时密钥派生、调试口防护等完整信任根议题。

## 核心线索

- GitHub：https://github.com/microtun/microtun-boot
- 首发来源：Show HN（91 points），2026-12
- 关联事件：NSA 2026-12-02 迁移呼吁、Anthropic×OpenAI 2026-12-05 联合声明、OpenSSH composite ML-DSA-87 commit
- 当前状态：试验中（prototype / source-available）
