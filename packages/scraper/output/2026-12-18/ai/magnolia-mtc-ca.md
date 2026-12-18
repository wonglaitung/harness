# Magnolia（Geomys Post-Quantum CA）

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | 用 **Merkle Tree Certificates (MTC)** 取代「X.509 证书链 + 传统 CT」：一条等价证书从 **13.3 kB 压到 2,300 字节**（约 5.8×），使后量子签名迁移在带宽/存储/运维上可行；提出 **stateful transparency-log-aware signing**，目标是「即便 CA 被攻破也无法对透明度日志隐瞒签发」。 |
| 采用广度 | ☆☆☆/5 | IETF 草案 `draft-ietf-plants-merkle-tree-certs`；**所有主流浏览器已表明 MTC 是前进方向**；已被纳入 Chrome Quantum Resistant Root Program Phase 2 申请；经 ACME（RFC 8555）标准协议下发。 |
| 时间新鲜 | ☆☆☆☆☆/5 | 2026-12-17 公告，优先目标是「按天/周而非月」上线。 |
| 社区热度 | ☆☆☆/5 | HN 153 points。 |
| **总体判断** | ✅ | **新范式（Web PKI 的后量子替换路径）** |

## 技术定义 (What)

Geomys（Filippo Valsorda 创立，Go 标准库密码学维护者、MTC 规范共同作者、Static CT / Sunlight 作者）构建的**免费、永久免费、欧洲运营**的公钥认证机构。证书通过 ACME 直接下发、**无需单独注册**，签发 MTC 而非传统证书链；配套 Crypto4A 的 FIPS 140-3 Level 3 HSM 与后量子 attestation。

## 行业痛点 (Why)

- 后量子迁移时钟被**加速**（NSA 关于经典非对称密码分析进展的公告），但 ML-DSA-44 + CT 的证书链约 13.3 kB —— 直接替换会把带宽与存储成本打到不可接受。
- 迁移需要「有人先把 MTC CA 跑起来」，否则 ACME 客户端与 TLS 栈无法落地实现。

## 旧范式 vs 新范式

- **旧做法**：X.509 证书链逐级私钥签名 + 独立 Certificate Transparency 日志（CT/Static CT），客户端校验链并查两个 CT SCT。
- **新做法**：证书内容挂在透明度日志/默克尔树里，客户端用**树证明（含一致性证明）验证**；签名总量从「每级一次」降为「整棵树一次」；并推动**日志感知的签名状态**，让被攻破的 CA 也无法隐匿签发。

## 生产力影响 (How)

- 网站运维：**ACME 客户端改配置即可**，无注册、无费用；迁移不再是「带宽预算问题」。
- TLS/ACME 客户端开发者：已有实验性服务 + Chrome Canary 测试根可直接对接调试。
- 对 AI 基础设施：后量子迁移是「所有 agent 都在 HTTPS 上跑」的底层前置条件，MTC 把它从多年工程变成季度级工程。

## 采用成本

- 网站侧：升级 ACME 客户端 + TLS 服务器即可，成本近 0，永久免费签发。
- 客户端/栈开发者：需要实现 MTC 验证逻辑（草案阶段，规范仍在演进）。
- 运营方：无 GA 日期承诺；早期服务为实验性。

## 采用案例

- Geomys：Go 标准库密码学维护、首个 ML-KEM 支持的 FIPS 140-3 验证模块、Sunlight（Static CT 实现）、Google transparency log witness programme 的生产 witness。
- Crypto4A：PQ 就绪 HSM、后量子 attestation、共同开发日志感知签名。

## 风险/局限

- 规范仍是 IETF draft，MTC「证书」尚无最终标准化形态；生态依赖浏览器根程序进度。
- 无 GA 时间承诺，早期可用性依赖实验服务。
- 透明度日志成为**关键可用性依赖**（树证明取不到 = 验证失败），运维 SLA 风险转移到日志侧。

## 核心线索

- 公告：https://blog.magnolia-ca.eu/hello/
- 组织：https://geomys.org/
- 规范：https://datatracker.ietf.org/doc/draft-ietf-plants-merkle-tree-certs/
- 发布时间：2026-12-17
- 当前状态：实验性（进行中）
