# Branch-per-Agent Typed World Model（Omnigraph）

## 技术定义 (What)
Omnigraph 是一个「对象存储原生」的图数据库，把「Agent 共享的类型化世界模型」当作一级产品对象：用 `.pg` schema 声明节点/边类型与约束，每次写入都强制校验；每次检索可在一次查询里混合图遍历 + 向量 ANN + 全文 + RRF 融合；最关键的创新是**分支（branch）**——每个 Agent 或任务拿到一个独立分支，改动先成为可评审的提案，经三方合并才进入 main，并支持整图时间旅行。整库数据以开放的 Lance 格式存在 S3/R2/Azure/本地盘，配置（图、schema、存储查询、embedding provider、Cedar 权限策略）以 `cluster.yaml` 声明，`cluster plan/apply` 收敛。

## 行业痛点 (Why)
长时序 Agent 的核心矛盾是「共享上下文 vs 并发写坏」。多个 Agent 同时读写的记忆库，要么加锁串行化丧失并行，要么互相覆盖产生不可审计的污染；而且记忆层与推理层绑死，Agent 必须是有状态进程，UI 也只能寄生在同一个进程里。

## 旧范式 vs 新范式
- **旧做法**：向量数据库（Pinecone/Qdrant/Milvus）只解决「检索」；Agent 记忆被写成「追加日志 + 摘要」或「一张共享的 key-value 表」；并发安全靠锁或干脆不管，出错后无法回滚到某个时刻的完整世界状态。
- **新做法**：记忆库即「带 schema 和版本控制的图」：Agent 与 UI 退化为**无状态消费者**，durable state 全在图里；写操作变成 Git 式分支提案 → 评审 → 三方合并，天然并行且可审计；schema 演化与权限（Cedar，服务端每次 mutation 强制）都是代码。对象存储解耦存算，让「世界模型」像仓库一样便宜。

## 生产力影响 (How)
直接解决多 Agent 协作的写冲突与可回滚性：一个 Agent 跑歪了只污染自己的分支，review 后丢弃即可，main 保持干净。检索无需在「图库 + 向量库 + ES」之间拼三套系统并手工做 RRF。对需要「决策可追溯」的场景（公司知识库、研发依赖图、实验记录），分支 + 时间旅行让审计从人工变成 `git diff`。

## 采用成本
中。单机 `curl | bash` 或 brew 安装即可，Studio 是原生 GPUI 桌面应用；真上手需要学 `.pg` schema DSL、`.gq` 存储查询和 Cedar 策略三套语言。集群模式涉及 writer ownership 转移与 bootstrap，学习曲线明显。当前 Cloud 仅 private preview。

## 核心线索
- GitHub：https://github.com/ModernRelay/omnigraph
- 来源：https://github.com/trending/rust?since=daily
- 发布时间：2026-11-28
