# Body-Facts Harness + Replay-Diff Gate（Cerulion）

## 技术定义 (What)
Cerulion 把「物理 AI 的 harness」定义为两件东西的组合：一是给模型用的 MCP 工具（看见并移动仿真的机械臂），二是**关于这台机器人身体的事实**——标定记录、关节限位、常量。第二条是新的：过去 harness 只给动作接口，现在把「身体的真实参数」一并作为 harness 的组成部分交给模型。与之配套的是一个可执行的验收范式：录一次真实运行（bag），回放必须逐字节一致；改动任意一个常量后回放必须失败并打印 `differs at x: recorded 0.3, replayed 0.25`。**回放差异即回归测试**。

## 行业痛点 (Why)
机器人策略的 benchmark 分数无法迁移到真机，因为「模型能力」和「身体参数」被混在一个黑盒里；换一台机械臂、换一次标定，同一策略表现就变了，却无法判断是模型退化还是身体参数漂移。而且 ROS 2 默认的进程间拷贝让高频控制回路极慢，实验不可复现。

## 旧范式 vs 新范式
- **旧做法**：harness = 一组 action API（关节位置/末端位姿）+ 一个评分脚本。身体参数隐含在仿真器配置文件里，模型看不见。复现性靠「同一份代码 + 同一份随机种子」，实际常因消息拷贝、调度抖动而不可复现。
- **新做法**：harness = 工具 + 身体事实（calibration record 作为 MCP 上下文），模型能读到「这条臂自己的标定」。复现性变成**可执行断言**：录 → 回放 → 一致即通过；改一个常量 → 必须失败且给出 first-divergence 坐标。回放差异成为物理 AI 的一等验收门。运行时侧用原生节点零拷贝共享内存（1 MiB 往返比 ROS 2 Jazzy 默认快 2687×），并支持 stock ROS 2 节点原样跑。

## 生产力影响 (How)
把「模型是否进步」与「身体是否漂移」解耦：score 涨了但 replay diff 出现在 x 轴，说明是标定问题不是模型问题。团队可以像对待单测一样对待每次真机改动——改常量必须让回放红。对 sim-to-real 迁移，这意味着可以在不开真机的情况下验证身体参数假设。

## 采用成本
中高。harness 首次安装约 4 GB、需要免费账号（模型调用自付）；运行时需要 C 工具链；ROS 2 试验需要 Jazzy/Docker。发布版发送粗粒度使用事件（可 `cerulion telemetry off`）。AGPL-3.0-only，商用需评估许可证。

## 核心线索
- GitHub：https://github.com/cerulion-inc/cerulion
- 来源：https://github.com/cerulion-inc/cerulion#harness-results
- 发布时间：2026-11-28
