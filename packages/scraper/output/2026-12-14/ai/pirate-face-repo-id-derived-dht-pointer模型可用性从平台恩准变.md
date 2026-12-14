# Pirate Face — Repo-ID-Derived DHT Pointer

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | 首次把「HF repo id」当作可推导的 DHT 键（BEP 44），用 `pf keep publish/resolve` 把 repo id → magnet 做成双向、可被任何人重建的协议级指针；并区分 DHT-only 指针与站点见证记录（witness record）两层信任 |
| 采用广度 | ☆☆/5 | 早期。单一组织实现，但以 hook 形式覆盖 transformers / diffusers / `hf download` 全域，并对 ComfyUI / Ollama / qBittorrent / Transmission / spill 做了适配，兼容面广 |
| 时间新鲜 | ☆☆☆☆☆/5 | 2026-12 首次公开出现（HN 帖 2026-12-12 前后），远小于 6 个月 |
| 社区热度 | ☆☆☆/5 | Hacker News「Deterministic BitTorrent Infohashes for Open-Weight Models」300 points，属项目类型内的高共鸣（工具类 ≥150 即可视为验证） |
| **总体判断** | ✅ | **新范式（概念创新 + 时间新鲜 + 社区共鸣 三项满足）** |

## 技术定义 (What)

把「模型仓库 id」变成协议坐标，而不是 API 路径。

- **指针层**：`pf keep publish FILE.torrent --repo org/model` 把 magnet 写进 BitTorrent DHT（BEP 44），键由 repo id 推导，任何人可写、可读；一条指针最多保留 4 个 torrent，不覆盖他人已发布的内容。
- **校验层**：字节在被信任前必须过两次检查之一——在线时对 Hub 的 SHA-256 指纹，Hub 不可答时对 torrent 自身 piece hashes（infohash 已承诺内容）。这意味着「去中心化」不等于「降级安全」。
- **工作层**：`pf work` 把队列中的模型从 Hub 流式读进内存直接建 torrent，**模型字节不落盘**；每几秒保存已完成 piece 与未完成文件的 SHA-256 状态，中断可续。
- **信任边界**：作者明确写道「anyone can write it, so it is a way to find a torrent, not proof of where it came from」——指针负责**发现**，infohash 负责**证明**。这是一个被显式拆开的两段式信任模型。

## 行业痛点 (Why)

开源权重的「开源」实质是「平台转发」。当前生态的复现性单点：

1. 模型被下架、账号被封、gated 策略变更 → 论文无法复现、生产依赖断裂；
2. 现有镜像（HF mirror / ModelScope / 云对象存储同步）只是把同一份中心化决定换个地址，**没有改变谁有权决定该文件是否存在**；
3. 把权重 vendor 进自己仓库成本极高，且对外部不可发现。

Pirate Face 的答案是把「持久性」从平台的商业决策里拿出来，交给持有副本的人。

## 旧范式 vs 新范式

- **旧做法**：`from_pretrained("org/model")` → HTTPS 请求 → 平台说没有就没有。持久性 = 平台的善意 + 你的镜像预算。
- **新做法**：`from_pretrained("org/model")` → 装了 hook 之后自动走 swarm → 失败才回落 Hub。持久性 = 全世界的 seed 者 + 一个可推导的 DHT 键。顺序可用 `PF_HF_FIRST=1` 反转，即「Hub 优先、swarm 兜底」。

## 生产力影响 (How)

- 复现性：论文/评测的「模型消失」风险从制度问题降为工程问题（seed 即可）。
- 成本：组织间流量从中心出口转为 P2P，热点模型的重复下载被摊薄；`pf smart-seed --budget 200G` 允许只在容量预算内补最稀缺的文件。
- 运维：多了一条「Hub 挂掉时自动降级」的路径，而不是硬失败。
- 可审计：`pf origin <path>` 回答「这几个本地文件是哪来的」，对供应链审计有直接价值。

## 采用成本

- 安装：`uv tool install pirateface`，Python 3.12/3.13，一条命令。
- 账号：需 `PIRATEFACE_KEY`（首次询问后本地保存）。
- 资源：下载默认参与上传；可用 `PF_NO_UPLOAD`（限 1 B/s）、`PF_MAX_UPLOAD_RATE`、`PF_NO_DHT` 收紧。
- 学习曲线：约 30 分钟。真正的认知门槛是理解「不 seed，指针就指向虚空」——这是该范式的参与义务。

## 采用案例

- **transformers / diffusers / hf download 生态**：装 hook 后三条路径同时获得 swarm 下载，代码零改动。
- **ComfyUI 用户**：`pf seed --comfyui DIR` 按内容哈希匹配权重文件，把已有本地权重直接转为可被他人获取的副本。
- **qBittorrent / Transmission / spill 用户**：`pf index --add` 把整份 magnet 索引灌入现有客户端，不必迁移工具链。

## 风险/局限

- **指针可被任何人写**：这是设计选择也是攻击面——DHT 指针可能指向垃圾或无关 torrent，必须依赖 infohash 校验拦下（客户端会拦，但用户体验上表现为「下到一半失败」）。
- **seed 义务**：没有长期 seed 者，指针等于装饰。这是社区公共品问题，不是技术问题。
- **法律/合规风险高**：命名与定位（"Pirate"）天然处于版权争议区；企业环境需法务评估。
- **与官方 Hub 的关系不明**：作为 hook 拦截官方下载路径，一旦 Hub 变更客户端行为可能失效。
- **索引时效**：站点不可达时依赖本地镜像的 weekly shard，新模型存在最长约一周的可见性延迟。

## 核心线索

- GitHub：https://github.com/pirateface/pirateface_cli
- 规格文档：https://github.com/pirateface/pirateface_cli/blob/main/docs/PACKING_SPEC.md
- 站点：https://pirateface.co
- 首发来源：Hacker News「Deterministic BitTorrent Infohashes for Open-Weight Models」（300 points）
- 发布时间：2026-12（首现），远小于 6 个月
- 当前状态：活跃（公开 beta，CLI 0.x，规格仍在演进）

## 为什么这是新范式（判断依据）

满足 3 项：
1. **概念创新**：把「repo id → DHT 键 → torrent infohash」串成可推导的发现链，并显式把"指针=发现"与"infohash=证明"拆成两段信任。此前无人把模型分发建立在可被任意第三方重建的协议指针上。
2. **时间新鲜**：2026-12 首现。
3. **社区共鸣**：HN 300 points，且规格文档被独立提交（说明有人只看了协议就转发，而非只看产品页）。
