# ArchLang

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆/5 | 三点独立创新合流：①**错误码即修复指令**（W_BEDROOM_NO_W 附带"你的 AI 可以套用的 fix"）②**impact --lock 可证明爆炸半径为零**（8 elements moved, 8 held；`--lock r_live,r_hall,d_front` 后 nothing locked moved）③**字节级确定性**（同文本同字节输出）+ **3D 由同一源文件挤出并与平面交叉校验**（每个 3D 元素必须源自平面元素、每个实体必须闭合） |
| 采用广度 | ☆☆/5 | 尚早期：单一 playground + `archlang-3d` 独立包；未见第三方集成。但"Agent 可套用的错误码"这一接口模式可迁移到任何强约束 DSL |
| 时间新鲜 | ☆☆☆☆/5 | Show HN 首发，属近期新产品；语料与错误码体系仍在快速补齐（3D 明确列出未支持项） |
| 社区热度 | ☆☆☆/5 | HN 156 points（Show HN 门槛 50，属中上），讨论集中在"平面图即代码"与自检能力 |
| **总体判断** | ✅ | **新范式（限界明确：空间/建筑因子的 Agent 闭环模板）** |

## 技术定义 (What)

ArchLang 把平面图写成 `.arch` 文本文件，编译成 SVG / DXF / PDF，并由 `archlang-3d` 从同一文件挤出 3D 预览。它卖的不是渲染质量，而是三件工程性质：

1. **Exact**——面积与可达性由编译器计算（`describe()` 输出 Living/Kitchen 27.3 m² / 净 25.52 m² / 可达 yes），同一文本字节级复现同一图纸。
2. **Change one line, see what moved**——`impact` 报告"N 个元素移动、M 个保持"，`--lock` 则断言指定元素一个都没动。
3. **It checks itself**——违规（不可达房间、洞口偏离墙体）返回**带错误码 + 可套用修复**的消息，官方措辞是"a fix your AI can apply"；其余检查标注为 advisory。

## 行业痛点 (Why)

Agent 在强约束领域（建筑、制造、硬件）卡在**迭代闭环**而非生成能力：改动是图形事件而非可 diff 文本，校验是人工审图而非可编程返回值，连带影响只能靠经验重看。Agent 因此只能交初稿，无法"改 → 验 → 再改"。

## 旧范式 vs 新范式

- **旧做法**：交互式 CAD/BIM 绘图 + 人工审图；尺寸改动的连带影响靠人重看图；Agent 输出"看起来对"的图，无法自证。
- **新做法**：图纸是文本的确定性函数；校验失败返回「错误码 + 修复动作」；修改爆炸半径由 `impact` 列举、由 `--lock` 证明为零。Agent 在可断言的回路上跑参数扫描与回归测试。

## 生产力影响 (How)

- **对 Agent 工程**：示范"错误信息不是散文，是给 Agent 执行的补丁"这一接口原则——把领域规则编译成机器可消费的失败原因。
- **对建筑/家装**：户型变成可脚本化、可 CI、可批量试错的参数化资产（knobs、for 循环、kit-of-parts、`right-of` 关系式）。
- **对可靠性**：`--lock` 是"没有回归"的可验证断言，而非"我看了一遍"。

## 采用成本

- 学习成本：一套新领域语法（房间/墙体/洞口、关系原语、parametric、组件）。
- 能力边界：3D 仅由同一源挤出（无坡屋顶、无栏杆、无剖面/立面/BIM）；除可达性与面积外的检查为 advisory。
- 生态：早期，无 CAD/BIM 互操作标准。

## 采用案例

- **Laneway House / Hillside Villa / Courtyard Family House**：从单间到多层再到公共建筑（Museum、Library Pavilion、Health Centre），展示同一语法覆盖住宅与公建谱系。
- **Knob Flat（BEDROOM 3300 → 3900）**：同一参数两值出图，`impact` 精确报出 8 moved / 8 held——这是 Agent 做方案试错所需的最小可验证单位。

## 风险/局限

- **非全审图工具**：除面积与可达性外，检查为 advisory，不能替代结构与规范审查。
- **3D 与 BIM 缺口**：无剖面/立面/BIM 层，短期无法进入施工图流程。
- **生态孤岛风险**：自有格式，缺 BricsCAD/Revit/IFC 互操作，跨工具协作需导出 DXF 桥接。
- **"错误码即修复"的反面**：若修复动作被 Agent 盲套，可能产出语法合法但设计荒谬的方案——校验规则覆盖度决定这套范式能走多远。

## 核心线索

- 官网：https://archlang.uk/
- Playground / Show HN 来源：https://playground.archlang.uk/
- 3D 说明：https://archlang.uk/3d ｜ 检查项：https://archlang.uk/analysis ｜ 错误码：https://archlang.uk/errors
- 发布时间：2026-12（Show HN 156 points）
- 当前状态：活跃（早期，能力项显式标注未支持部分）
