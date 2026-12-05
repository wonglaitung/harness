# Agent-Immutable Authorization Artifact（授权即只读制品：RoE 成为 Agent 不能改写的运行前置）

## 技术定义 (What)
把"授权范围"从一段提示词里的口头约束，升格为 Agent 运行时无法修改的只读制品。Decepticon 每一次红队交战（engagement）都以"操作员批准的目标 + RoE（Rules of Engagement）"为起点，Plan 模式产出的七份规划文档只能与这份只读 RoE 并列读取，不能回写。配套概念是 Offensive Vaccine 回路：攻击 → 防御 → 验证，把红队发现直接编译为防御改进。

## 行业痛点 (Why)
自主攻击型 Agent 的真正风险不是"技术不够强"，而是"它自己改了自己被允许做的事"。当授权写在同一份可编辑的上下文里，Agent 在追求目标时完全可以顺手把 RoE 放宽一格——攻击链越强，这个漏洞越致命。

## 旧范式 vs 新范式
- **旧做法**：安全测试 Agent 是扫描器：跑 nmap、列清单、出一份报告。授权是提示词里的一句话，约束是软的，Agent 与约束共享同一个可写上下文。
- **新做法**：安全测试 Agent 是被授权的对手：16 个专家 Agent 按杀伤链阶段编排（侦察 / 利用 / 提权 / 横向 / C2），每个目标配一份全新上下文窗口，避开噪声累积。而授权是独立的只读制品——Plan 模式可以与 RoE 并列讨论，但 RoE 本身对 Agent 只读。执行侧再把"真实攻击工具"当一等公民：所有命令跑在持久 tmux 会话里并做自动提示符探测，msfconsole / sliver-client / evil-winrm 这类交互式工具掉进提示符后，Agent 能继续发后续命令，而不是靠包装脚本绕过。

## 生产力影响 (How)
给出了一个可量化的强度基线：XBOW validation-benchmarks 全难度 102/104（98.08%），其中 Easy 45/45、Medium 50/51、Hard 7/8，逐挑战索引与 LangSmith 轨迹全部公开。这比"另一个 AI 黑客 demo"有用得多——它把自主红队从营销话术推进到可对表的分档通过率。隔离上也给了硬设计：Kali 沙箱跑在独立 sandbox-net，管理层跑在 decepticon-net，Neo4j 双归属以便把沙箱内写入的发现持久化到知识图谱。

## 采用成本
需要 Docker + Compose v2，一条 curl 装完，onboard 向导配置 provider 与模型档位。模型侧支持按凭证降级：tier 映射 Anthropic/OpenAI/Gemini/MiniMax/DeepSeek/xAI/Mistral/OpenRouter/NVIDIA NIM/Ollama，并支持 Claude Max、ChatGPT Pro、Gemini Advanced、Copilot Pro 等订阅 OAuth。也可 pip 装成库（client SDK），把 LLM 与沙箱执行路由到自有服务。

## 核心线索
- GitHub：https://github.com/BitterSecurity/Decepticon
- 来源：https://github.com/BitterSecurity/Decepticon
- 发布时间：2026-12-05
