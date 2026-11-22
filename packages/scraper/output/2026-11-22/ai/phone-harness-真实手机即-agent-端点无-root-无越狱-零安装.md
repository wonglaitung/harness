# Phone Harness

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | 提出「真机即 Agent 端点」：复用 iPhone Mirroring / adb 作为 I/O 总线，手机侧零安装，把设备差异收敛进一个 CLI + skill |
| 采用广度 | ☆☆/5 | 已支持 Claude Code / Codex / Grok Bot 等 harness，有云端真机服务；下游引用暂少 |
| 时间新鲜 | ☆☆☆☆/5 | 2026-11 GitHub trending（Python 日榜 125 stars/day） |
| 社区热度 | ☆☆☆/5 | GitHub trending 上榜，HN 侧尚待观察 |
| **总体判断** | ✅ | **新范式（设备层：Real-Device Agent Endpoint）** |

## 技术定义 (What)

让 Claude Code、Codex 或任意 Agent 操作**你自己的真实手机**：iPhone 走 macOS 的 iPhone Mirroring 窗口（需辅助功能 + 录屏权限），Android 走 adb（macOS/Linux/Windows），云端则是托管真机（Android over adb，iPhone over HTTPS）。手机端不装任何东西、不越狱、不要 Xcode。

Agent 侧只有四个语义动作：

```
● agent: wants to open Weather
● find_text("Weather") → (400, 468)
● tap(400, 468) → reads the screen → forecast is up
✓ done
```

## 行业痛点 (Why)

1. **模拟器没有真实世界**：模拟器里没有真实账号、真实定位、真实支付与 2FA，"帮我叫车/下单/回消息"这类任务根本没法端到端验证。
2. **真机自动化过去 = 越狱 + 注入**：等于把「用户真的在用的那台设备」排除在 Agent 可达范围外。
3. **云真机过不了风控**：指纹、SIM、运营商号码、2FA 让大批云手机在真实 App 里立刻被识别。

## 旧范式 vs 新范式

- **旧做法**：Android 模拟器 / 云手机里跑 Appium、UIAutomator，或浏览器 CDP 自动化；真机则意味着越狱、注入、维护私有 API。
- **新做法**：复用操作系统**已有**的投屏与输入通道（iPhone Mirroring / adb）当 Agent I/O 总线，手机侧零安装；Agent 只看到语义动作，设备差异被 CLI + skill 吸收。

## 生产力影响 (How)

- Agent 首次能操作「用户本人正在用的那台手机」，真实账号/定位/支付/2FA 天然存在，不必造沙箱。
- 接入被压缩成「给 Agent 发一段 setup prompt，agent 自己装 CLI、自己问用哪台手机、自己走需要人手的步骤」——这是 skill 分发的自我安装形态。
- `phone-harness doctor` 做环境自检，把「权限/通道」这类最容易卡住的环节变成可诊断对象。

## 采用成本

约 15–30 分钟。iPhone 需 macOS 15+ / iOS 18+ 配对并授予辅助功能 + 录屏；Android 需 USB 调试；云真机需订阅。日常使用依赖 Mac 常开（iPhone 路线）。

## 采用案例

- **Waymo 叫车演示**：任务 "Buy me a Waymo to Delah Coffee from my current location"，Agent 在真实 iPhone 上完成叫车（README 内 GIF）。
- **多 harness 兼容**：Claude Code / Codex / Grok Bot 均可通过同一 skill 接入。

## 风险/局限

- iPhone 路线强绑定 macOS + iPhone Mirroring，非 Mac 用户只能走 Android 或云真机。
- 云真机服务提供「stealth、真实号码、无限设备」，本质上是在帮 Agent 规避平台风控——平台条款与合规风险明显。
- 让 Agent 持有真实支付与 2FA 能力，等于把最高价值凭证暴露给自动化；需要额外的授权边界与审计。
- 屏幕坐标点击对分辨率/语言敏感，`find_text` 失效时需要回退到视觉定位。

## 核心线索

- GitHub：https://github.com/phone-harness/phone-harness
- 首发来源：GitHub Trending (Python, daily)
- 发布时间：2026-11
- 当前状态：活跃（Trending 125 stars/day）
