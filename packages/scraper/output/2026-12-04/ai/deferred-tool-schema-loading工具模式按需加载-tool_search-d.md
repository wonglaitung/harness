# Deferred Tool Schema Loading（工具模式按需加载 / tool_search + defer_loading）

## 技术定义 (What)
把「工具库」从「每次请求都必须全量序列化进 prompt 的前缀」改造成「常驻待命 + 按需取回模式」的两层结构。Gemini Interactions API 新增一个 tool_search 工具，配合在任意 function 上标注 defer_loading: true，模型仍然能看到被延迟工具的「名字 + 描述」（因此知道有什么可用），但完整的参数 JSON Schema 不进上下文；当模型决定要用某个工具时，它先发一次 tool_search_call 按名索取，API 在同一请求内把 schema 注入并随即产出 function_call。整个过程三步都记录在 interaction.steps 里（tool_search_call → tool_search_result → function_call），可审计、可调试。同时支持 client 侧执行：声明 execution: "client" 后由你自己的工具注册表/向量索引/权限过滤器完成检索，因而还能在会话中途把新接入的集成的工具暴露出来。关键是它和后缀缓存兼容——被延迟的 schema 不出现在 prompt 开头，加载的 schema 追加在对话后段，缓存的 prefix 逐轮保持不变。

## 行业痛点 (Why)
Agent 的工具数量正在从「几个」膨胀到「几十上百个」（MCP server 一接就是一整片）。但每个工具的完整参数 schema 都要在每次请求里重发一遍：输入 token 线性膨胀、延迟上升，而且候选工具列表越长，模型选错工具的概率越高。这是一种双输——花钱买的是「可能用不到的定义」，同时还买到了更差的准确率。而如果为了省 token 把工具裁掉，就丧失了能力面。

## 旧范式 vs 新范式
- **旧做法**：要么「全量声明」——把所有工具的完整 schema 塞进每次请求，token 与延迟随工具数线性增长，选择准确率随候选集增大而下降；要么「静态裁剪」——预先手工挑选一个子集，牺牲能力面换取成本，且无法应对任务中途才浮现的需求。
- **新做法**：工具库作为「常驻待命层」：模型始终知道全部工具的「名与述」（廉价的路由信息），但 schema 是惰性资产，只在被点名的瞬间取回并计费。成本从「工具数 × 请求数」变成「实际加载的 schema × 剩余轮数」。同时因为 schema 追加在后段，prompt 前缀的缓存不被破坏，与 mid-conversation instructions 属同一族「不失效缓存的可变会话」设计。

## 生产力影响 (How)
直接改变 Agent 的规模化成本曲线：接入几十个 MCP server 或上百个内部函数时，不必再在「能力完整」与「token 可控」之间二选一。对平台方而言，tool_search 把「工具检索」变成模型服务端的内建步骤（无需自建索引或托管），使工具目录的规模上限显著抬高；对 Agent 框架方而言，client-side 变体让已有的工具注册表与按用户权限过滤的逻辑继续有效，还能在会话中途动态增加工具。

## 采用成本
低。官方口径：无需建索引、无需托管任何东西，服务端执行；代码改动仅为「加一个 tool_search 工具 + 在长尾工具上打 defer_loading 标记」。计费无额外费用，按标准输入 token 计（tool_search 自身占一小块固定输入，被加载的 schema 自加载那轮起按输入计价）。需 Gemini 3.6 及以上（含全部 Gemini 4）。仅支持 function tools，MCP server 工具支持 defer_loading 但 mid-conversation 的增删暂不支持 MCP。

## 核心线索
- GitHub：
- 来源：https://blog.google/innovation-and-ai/technology/developers-tools/gemini-api-tool-retrieval/
- 发布时间：2026-12-04
