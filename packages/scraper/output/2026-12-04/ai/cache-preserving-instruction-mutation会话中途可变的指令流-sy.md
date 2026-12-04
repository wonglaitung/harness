# Cache-Preserving Instruction Mutation（会话中途可变的指令流 / system_input 步）

## 技术定义 (What)
把 system instruction 从「会话开始时一次性设定、之后只读的前缀」改造成「可在任意轮次追加、且不使 prompt cache 失效的一等会话步（system_input）」。该步与 user_input / model_output 并列出现在会话历史里，享有与顶层 system_instruction 同等的权威（优先于用户消息），冲突时以最近者为准。工具集同理：顶层 tools 列表保持不变，改用 added_tools / removed_tools 做增量增删（先处理 removed 再处理 added，因而可就地替换定义），从而在长会话中改变 Agent 的能力面而不重算整个前缀。

## 行业痛点 (Why)
长时序 Agent 跨越数十到数百轮，期间规则、权限、可用工具本来就在变（工作区设置、账户权益、预算上限、依赖下线、鉴权前后）。但过去只有两条路，且都是坏的：①把新指令塞进 user message —— 权威等级不对，且用户可仿冒；②改写 system_instruction 或 tools 列表 —— 直接击穿 prompt cache，整个历史重算，成本与延迟双爆。开发者被逼在「正确性」与「经济性」之间二选一。

## 旧范式 vs 新范式
- **旧做法**：系统指令与会话前缀的对称假设：一次声明，全程只读。想改就得重写前缀 → cache 失效 → 全量重算。工具目录也必须开局全量声明，哪怕只用得上其中三个。
- **新做法**：append-only 的权威注入：指令与工具变更作为独立 step 追加在当前轮边界，前缀逐字节不变，cache 持续复用。工具成为可增量演化的能力集（added/removed），而不是开场时的一张静态清单。变更历史天然成为可审计的编排轨迹。

## 生产力影响 (How)
1) 长会话成本结构改变：改规则不再等于全量重算，缓存命中率可维持；2) 权限可以真正做到「按状态授予」——鉴权后加写工具、退回只读时移除；3) 大工具目录变得可行：开局只声明少量，按需挂载；4) 多轮 Agent 的 trace 变成按 step 有序可审计的记录（system_input 作为独立条目出现）。

## 采用成本
低。无额外费用，system_input 内 token 按标准输入价计费；仅需把原先「拼在 user message 里的规则」迁移到 system_input，并改为维护增量工具集。注意：仅支持 function tools，暂不支持 MCP server tools；后端仍必须自行对每次函数调用做授权。

## 核心线索
- GitHub：
- 来源：https://blog.google/innovation-and-ai/technology/developers-tools/gemini-api-mid-conversation-updates/
- 发布时间：2026-12-04
