# Dedalus Machines (DM) — Disk-as-the-Computer

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | 明确立论：**「The network is the computer」→「the disk is the computer」**；配套自研 `dedalusfs`（100% POSIX、无底层磁盘、对象存储背书）+ WAL-over-S3 检查点模式 |
| 采用广度 | ☆/5 | 尚无第三方采用证据（首发数小时） |
| 时间新鲜 | ☆☆☆☆☆/5 | Show HN 2026-12-14/15（发布 14 小时前） |
| 社区热度 | ☆☆☆/5 | Show HN 122 points / 54 comments（评论中已有明确的成本质疑） |
| **总体判断** | ✅ | **新范式（早期）** |

## 技术定义 (What)

Dedalus Machine 是把 **compute 与 storage 完全解耦**的全虚拟化 VM：磁盘不焊在机器上，而是活在对象存储里（"11 nines" 持久性）。空闲时 VM 休眠、**不再占用 CPU 与 RAM，成本归零**；被唤醒时毫秒级恢复，文件原封不动（**且与磁盘大小无关**）。CPU / RAM / 存储**在线热调整，无需重启**；宿主宕机则自动在另一台主机按最后一次已提交文件系统状态重建。

## 行业痛点 (Why)

Serverless 与 VM 之间的空档 15 年没人填：Lambda 无 root、无 Docker、15 分钟上限、无持久磁盘；EC2 有 root 但按「已 provision」计费、扩缩容是「研究项目」、磁盘只能长不能缩且 6 小时一次、冷启「两分钟」。作者的核心洞察是：**这个原语一直不存在**，所以「一千万个 Agent」的成本模型根本立不起来。

## 旧范式 vs 新范式

- **旧做法**：常开 EC2（空转也要付费）/ Lambda（无 root、无 Docker、15 分钟、磁盘靠 VPC+挂载点续命）/ EBS（按 provision 计费、6 小时一次 resize、不能缩、需手动 resync 文件系统）。
- **新做法**：**磁盘＝计算机**。写入先落本地日志（本地盘速度），再以「WAL blocks over S3」模式检查点化到对象存储。存储层是 `dedalusfs`（POSIX 兼容、无磁盘、对象存储底），计算层可随时生灭、可跨 AZ / 跨 region / 跨云迁移。

## 生产力影响 (How)

- **Agent 的经济模型被改写**：idle → 成本 0，wake → 毫秒级 + 全部文件在位。「常驻 Agent」不再等于「长期付一台机器钱」。
- **热扩容成为原语**：CPU/RAM/存储 runtime resize，不需要 reboot，也不需要给操作系统发 TRIM。
- **故障模型简化**：宿主死了自动按已提交状态在新宿主重建 —— 把「Stranded instance」变成非问题。
- **递归虚拟化天然支持**：真 VM、自己的 kernel、root、Docker、`/dev/kvm`，可「DM 里再开 DM」。

## 采用成本

中等。是托管服务（API/CLI/SDK），不是自托管；成本结构评论已被质疑（见风险）。

## 采用案例

- **AI Agent 的持久环境**：官方定位是「给 Agent 一个有持久化的环境去跑代码、保留工作」，SDK/HTTP API/CLI 三种接入。
- **跨云迁移**：compute 可换 AZ/region/云而文件不动（作者称另文详述）。

## 风险/局限

- **价格不具竞争力（HN 首条高赞评论）**：用户报「我的负载 400 美元/月，Scaleway 独服 20 美元/月」—— 云税是否被接受取决于 Agent 时代工时是否还绑人类工时。
- **自研文件系统风险**：`dedalusfs` + 弃用 FUSE（"if you use FUSE, I pray for you"）说明实现难度极高；POSIX 完备性声明需要独立验证。
- **成熟度**：私有核心 + 单人主导发布叙述，SLA/持久性数据尚未被第三方复算。

## 核心线索

- 官网：https://dedaluslabs.ai
- 文档：https://docs.dedaluslabs.ai
- 首发来源：Show HN「Putting the E back in EC2」— https://news.ycombinator.com/item?id=50905886
- 发布时间：2026-12-14/15
- 当前状态：活跃（公测）
