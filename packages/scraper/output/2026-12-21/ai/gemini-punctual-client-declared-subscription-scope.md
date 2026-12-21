# Gemini Punctual Critical — Client-Declared Subscription Scope（订阅范围由客户端声明）

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | 把一类新漏洞类别命名清楚:**推流式订阅系统的授权检查发生在「对象」上,而不发生在「路径前缀」上**。Punctual 给每个对象设 owner;Gemini 的 per-user 通知流对象 owner 被设为 `is_public`,而 user ID 只出现在 objectPath 前缀里——所以「前缀匹配到了我的 ID」不等于「我被授权」。结果是未登录、无 cookie、无 OAuth 即可订阅,拿到**跨账号**的 chat 标题与 ID |
| 采用广度 | ☆/5 | 单点披露（作者自述 PoC）;但模式具备可外推性:任何「客户端声明 watch 路径 → 服务端按事件流推回」的架构（Datastore/Firestore/Spanner tailer 类）都在射程内 |
| 时间新鲜 | ☆☆☆☆☆/5 | 2026-12-19 撰写,当月首发 |
| 社区热度 | ☆☆☆☆/5 | HN **410 points** |
| **总体判断** | ✅ | **新范式（订阅范围 ≠ 授权范围 / 通知路径即数据出口）** |

## 技术定义 (What)
Gemini web 的长任务进度靠 Google 内部服务 **Punctual** 推送:浏览器注册一个 *watch*,声明自己关心哪些「类型化对象路径」,Punctual 通过 WebChannel 把变更流回来。作者发现 watch 的 objectPath 里含有自己的 user ID,于是把该段去掉后重新注册——watch 照样被接受,并推回**别人的** chat 更新。关键证据:请求私有对象时正确返回 `[16] UNAUTHENTICATED`;但受影响的 Gemini 通知流的 owner 是 `is_public`,路径里的 user ID 只用于匹配事件、不用于鉴权。四组对照（私有对象被拒 / topic 拼错无流 / 编造 ID 无流 / 受影响 feed 跨账号推流）排除了「回显」可能。

更狠的一点:**chat 标题本身就是路径的一段**（`objectPath.parts[2].string`）,且在任务还标着 `in_progress` 时就已经出现在事件里。路径首段是稳定假名标识符,可跨多条事件关联同一人（
"Vienna to Zurich by Train" / "Zurich Salary After Tax" / "Notice Period in Austria" → 同一 user ID）。事件还带 `changeTimeMicros`、Spanner `spannerWriteCommittedMicros` 与 tailer 扫描时间戳。

修复验证的口径也很值得学:作者**分开检查两处**——watch 注册是否被接受,与读 channel 是否返回数据——因为 bug 就落在前者。

## 行业痛点 (Why)
现代实时后端普遍把「订阅/查询」做成客户端声明的路径匹配 + 服务端推流。授权模型一旦按**对象**建立,而路径前缀里塞了身份字段,就容易出现「看起来是按你的 ID 过滤的、实际只是匹配字符串」的错觉。这类 bug 在未登录状态下即可复现,零交互、零诱导点击、受害者无需做任何事。

## 旧范式 vs 新范式
- **旧做法**：IDOR 审计看「我能不能拿到别人的对象 ID」。拿到 ID 是前提。
- **新范式**：不需要任何 ID——**订阅本身就跨账号**。审计对象从「对象访问」转向「订阅范围的声明与授权边界」;并要检查 `owner` 字段语义（`is_public` vs per-user）与路径字段的鉴权参与度。

## 生产力影响 (How)
给安全评审一份可复用的检查表:① watch/query 的 scope 是谁定的?② 对象 owner 语义是什么?③ 路径里的身份字段参与鉴权还是仅参与匹配?④ 「注册被接受」与「读到数据」是否分开断言?此外,标题/文件名一类**元数据直接编码进路径**的设计,会把私有内容升格为推送事件载荷。

## 采用成本
零成本理解;作为审计模板可直接用于任何长任务推送/实时订阅架构。

## 采用案例
- 作者的 PoC 脚本:仅统计入站事件数量,未阅读他人标题、未打开他人会话。
- 报告中的对照实验(4 组)即为最小可复现验证集。

## 风险/局限
- 单一产品、单点披露,外推需自行验证。
- 文章为负责任披露后撰写;修复口径以 Google 为准（作者通过「分开检查 watch 与读流」来确认修复）。
- 事件字段名/类型来自作者报告中已脱敏样本,示例标题与 ID 为合成数据。

## 核心线索
- 原文：[How I Got a Live Feed of Everyone's Gemini Chat Titles](https://paul.koeck.dev/writeups/gemini-chat-titles)
- 首发来源：Hacker News（410 points, 2026-12-20）
- 发布时间：2026-12-19
- 当前状态：已披露并验证修复
