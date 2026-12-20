# ATor — Swarm Triage as a Public Coordination Artifact

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | 把「种子健康度」从客户端私下状态改造成**可公开查询、可分配志愿者的调度制品**：每 2 小时自动 scrape UDP tracker → 输出 danger level 分级（Dead/Critical/Endangered/Healthy）→ **Bulk Seed Generator** 按你「可用磁盘空间」反推该抢救哪些种子。并给出显式的**优先级公式** `score = (seeders + 0.1*leechers) * (size/avg_size) + random(0,2)`，用随机抖动把志愿者摊开、避免全部涌向同一批 |
| 采用广度 | ☆☆/5 | 单项目，尚无第三方集成；但方法本身（tracker scrape → 分级 → 预算内分配）可复用任意 swarm |
| 时间新鲜 | ☆☆☆☆☆/5 | Anna's Archive 于 **2026-12-16** 下线，ATor 数日内上线并登顶 HN —— 距抓取 < 4 天 |
| 社区热度 | ☆☆☆☆☆/5 | HN **1,437 points**（当日最高档） |
| **总体判断** | ✅ | **新范式（方法层）** |

## 核心数据（首发现场）

- 受影响 swarm：**25,386 torrents / 167M files**
- 💀 Dead（0 seeder）：6,390 torrents / **321 TB**
- 🔴 Critical（1–2）：7,194 / 218 TB
- 🟡 Endangered（3–5）：9,196
- 🟢 Healthy（>5）：2,606
- **86% 的 swarm 处于 ≤5 seeders**

## 技术定义 (What)

一个有双面的工具：（1）**Web 仪表盘**——按危险度/来源库/体积筛选 25,386 个种子，一键复制 magnet；（2）**自托管工具链**——`scrape_swarm.py`（零依赖 UDP tracker 抓取，约 2 分钟/轮）→ `generate_json.py` → GitHub Pages 仪表盘，GitHub Actions 每 2 小时自动刷新到 `data` 分支。另有进行中的 **Book Search Index**（`.jsonl.seekable.zst` 元数据 → SQLite FTS，269M+ records，可断点续跑、坏帧跳过）。

## 行业痛点 (Why)

中心化托管方下线后，最濒危的种子**会静默死亡**——没有任何协调机制告诉「有余力的人」该去救哪一个。志愿者的磁盘预算是稀缺资源，缺少分配依据就变成随机撒网。

## 旧范式 vs 新范式

- **旧做法**：靠论坛帖/推特喊话「求补种」，信息滞后、无法比较、不区分紧急度。
- **新做法**：把 swarm 健康度做成**每 2 小时刷新的公开分级表**，并把「你该救什么」表达为一个**以你的磁盘空间为约束的分配函数**。

## 生产力影响 (How)

任何保种/镜像/归档场景（学术数据集、公共文档、开源发布物）都可直接照搬这套「scrape → 分级 → 预算分配 → 公开刷新」骨架。零依赖的实现（仅 Python 3.10+）使其部署成本极低。

## 采用成本

自托管：clone + 两条命令，约 5 分钟；抓取每轮 ~2 分钟。
建全量书目索引：需 ~577 GB 压缩元数据 + 100+ GB 输出 + 数小时 I/O。

## 风险/局限

- **法律灰色区域**：项目围绕 Anna's Archive 运作，其内容版权状态依司法辖区而异；引用其方法时须区分**协调手法**与**具体语料**。
- **健康度是快照而非承诺**：seeder 数为 tracker 上报值，churn 快，2 小时刷新对短命种子仍不够。
- **可被刷分**：优先级公式里的 `random(0,2)` 是设计选择而非对抗性防御。

## 核心线索

- 仪表盘：https://project-elyx.github.io/ATor/
- 仓库：https://github.com/Project-ELYX/ATor
- 讨论：https://project-elyx.github.io/ATor/（HN 1,437 points，2026-12-20 抓取）
- 发布时间：2026-12（Anna's Archive 下线 2026-12-16 后数日内）
- 当前状态：活跃（每 2 小时自动刷新）；Book Search Index 施工中
