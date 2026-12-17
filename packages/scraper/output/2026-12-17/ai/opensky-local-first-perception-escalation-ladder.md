# Opensky — Local-First Perception Escalation Ladder（本地优先感知升级阶梯）+ Subscription-as-Credential（订阅即凭证）

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | 把「桌面 Agent 截图给模型」改造成三级阶梯：① 先在本活跃窗口本地解析控件 ② 本地命中即可指认/点击，**不发新截图** ③ 只有本地失败才升级到模型。三者边界在 README 中被明确写成 `docs/commands.md#how-opensky-checks-a-target` |
| 采用广度 | ☆☆/5 | 已被多个 agent-OSS 讨论区引用；自身跨 macOS/Windows/Linux，支持 4 类连接（Codex 订阅 / Gemini Live / Ollama 本地 / OpenAI 兼容网关） |
| 时间新鲜 | ☆☆☆☆☆/5 | v0.8.0，发布窗口 2026-12；为 OpenAI Skydive 发布后数周内的开源回应 |
| 社区热度 | ☆☆☆☆/5 | HN 433 points（2026-12-17 抓取），对标 OpenAI 闭源产品 |
| **总体判断** | ✅ | **新范式（概念创新 + 时间新鲜 + 社区共鸣 3 维度）** |

## 技术定义 (What)

Opensky 是一个开源桌面 Agent（voice/text → 跨窗口操作）。但它的新意不在「会点鼠标」，而在**感知的成本阶梯**：

1. **本地优先解析**：指认控件时先读本活跃窗口的控件树，命中即本地解决；
2. **不发图即为最优**：本地命中后可「指认」或执行「不移动光标」的点击，**不产生新的截图-推理往返**；
3. **失败才升级**：只有本地匹配失败，才把截图交给视觉模型；
4. **编号寻址**：`show numbers` → `click 2`，把感知结果落成可复审的编号，再走 `Allow once / Cancel` 审批。

配套第二个概念：**Subscription-as-Credential（订阅即凭证）**——直接复用已有的 ChatGPT/Codex 登录态作为 Agent 的模型访问权，无需 API key；「Skip for now」可零账号、零密钥运行，仅靠本地命令（`label Hello`、`open downloads`）起步。

## 行业痛点 (Why)

- 桌面 Agent 的主流做法是**每一动作一轮截屏 + 一次 VLM 调用**，成本随动作数线性上升，且把整屏内容反复送到云端；
- OpenAI Skydive 是闭源、绑定 ChatGPT 订阅、macOS 优先——**可迁移性、审计性、隐私边界都不可验证**；
- 屏幕常含私有窗口，但 Agent 的「看」通常无边界。

## 旧范式 vs 新范式

- **旧做法**：Agent 每步调用 VLM 看屏 → 输出坐标 → 执行。感知成本 = 动作数 × VLM 调用；隐私 = 整屏外传。
- **新做法**：本地控件树优先 → 命中则本地闭环（零外传、零 token）→ 失败才升级 VLM。**感知被当作一个可降级的成本层级，而不是恒定开销。**

## 生产力影响 (How)

- 高频重复动作（点同一按钮、开同一目录）几乎零推理成本；
- 审批点（预览 + Allow once）让「Agent 动了我的电脑」变成可审计事件而非既成事实；
- 本地模式（Ollama + Whisper）可全离线运行，构成对订阅断供的对冲。

## 采用成本

分钟级：下载 DMG/exe/AppImage，授予 Accessibility + Screen Recording + Microphone。Linux 需装桌面工具；GNOME-on-Wayland 需配 portal；niri/Sway 为受限实验模式。

## 采用案例

- README 首屏案例：购物场景中「把评论调出来」→ Opensky 打开评论并**主动指出该评论对应的是白色版本而非粉色**（即：不只看屏，还校验了指称对象）。
- 企业/个人连接：Codex 订阅（快语音命令）、Gemini Live（边看边问）、Ollama+Whisper（离线）、OpenAI 兼容网关（自定义模型服务器）。

## 风险/局限

- **静默共享是明确风险**：README 用 IMPORTANT 标注 Gemini Live 与 MiniCPM Live **即使你沉默也共享麦克风与主屏**；`Listen automatically on launch` 会使其在启动即开始。
- Windows 无法操控提权窗口；Linux 分桌面环境能力矩阵（niri/Sway 禁用键盘与语音）。
- 追踪/审批是 Harness 侧的自述，第三方未能验证其「本地优先」是否覆盖所有路径。

## 核心线索

- GitHub：https://github.com/saadkamal/opensky
- HN 讨论：https://github.com/saadkamal/opensky （HN 433 points，帖名「Opensky – Open-source alternative to OpenAI Skydive」）
- 保密/隐私边界文档：SECURITY.md（"What leaves your computer"）
- 发布时间：2026-12（v0.8.0）
- 当前状态：活跃（MIT，CI + 每日更新检查，多平台签名安装包）
