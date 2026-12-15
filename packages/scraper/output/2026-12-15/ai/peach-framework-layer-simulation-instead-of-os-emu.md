# Peach — Framework-Layer Simulation instead of OS Emulation（框架层模拟取代操作系统仿真）

## 技术定义 (What)
Peach 是一个 clean-room 的 iOS/Android 模拟器。它不跑真实内核，也不模拟手机硬件，而是用**自己重写的平台框架实现**（UIKit、SwiftUI、Core Animation、Foundation 等 139 个 Apple 框架、约 66 万行 Swift + 约 69 万行 C++/ObjC++ + 约 99 万行 TypeScript）替代整个平台层：把 App 及其所有 native 依赖**从源码编译**（Swift→WASM、Kotlin→WASM），让每个系统 API 调用都落在 Peach 自己的实现上，再用 C++ 引擎在 macOS/Linux/iOS 和浏览器（WebAssembly + WebGPU）里原生渲染。

## 行业痛点 (Why)
现有模拟器两条路都有代价：Apple 的 iOS Simulator 需要把真实 iOS 框架重编译到 Mac（绑定 macOS/Xcode、不能上 Linux、不能进浏览器）；Android Emulator 要启动一个完整 OS 镜像（重、慢、冷启动以分钟计）。结果是「验证一个 App 在两端的真实渲染/交互」无法在 CI、Linux 容器或浏览器里低成本完成。

## 旧范式 vs 新范式
- **旧做法**：模拟设备：仿真内核 + 驱动 + 硬件，启动完整 OS 镜像，或者把真实框架重编译到宿主机（绑定特定宿主机）。跨端一致与浏览器可用性无法同时满足。
- **新做法**：模拟框架：只实现 App 直接交互的那一层（view 生命周期、布局、文本、输入、动画、渲染、存储、网络），跳过内核与驱动。同一份框架实现同时服务 Swift 与 React Native（一个 Swift view controller 与一个通过 Expo 模块访问的 RN 控件落在同一个 UIKit 控件上），因此修一次键盘避让/文本选择，两类 App 同时受益。共享引擎 + 合成器 + shell 让 iOS 与 Android 共用一套渲染栈。

## 生产力影响 (How)
把「App 渲染/交互回归」变成可在 CI 里存储并重放的确定性回放（65 个 App 有 stored replay，最新官方跑 30 个 Swift App、27 个跑完全部步骤），冷启动到可检视 UI 仅 0.95 秒，并可在 Linux 与浏览器中执行。130 个第三方 App 不改一行代码跑起来，305 个屏幕与 iOS 27 的像素差在 1% 以内（平均 0.20%）。此外揭示了一条工程细节：32 位目标会破坏 iOS 依赖 64 位语义的代码，Peach 编译到 64 位 WASM 并在浏览器边界才把指针收窄到 32 位。

## 采用成本
尚未宣布开放使用（当前为白皮书 + 闭源框架实现）。自建等价方案需要重写 139 个框架、约 250 万行代码且要持续追 iOS 27 行为，个人/小团队不可行；iOS View 之外的 Android View 框架尚在从 Android 17 源码翻译，View 类 Android App 目前不能跑。

## 核心线索
- GitHub：https://peachsim.com/why
- 来源：https://peachsim.com/why
- 发布时间：2026-12-15
