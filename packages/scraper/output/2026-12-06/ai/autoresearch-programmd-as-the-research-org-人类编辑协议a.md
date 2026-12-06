# autoresearch — program.md as the Research Org (人类编辑协议，Agent 编辑代码)

## 技术定义 (What)
Karpathy 的 autoresearch 把「AI 做研究」重构成一个文件权限问题：仓库只有三个关键文件——prepare.py（固定，不可改）、train.py（Agent 唯一可改）、program.md（人类唯一可改）。人类不再写模型代码，而是写描述「研究组织如何运作」的 Markdown；Agent 在固定 5 分钟训练预算内反复改 train.py、训练、看 val_bpb、决定保留或丢弃，一晚约 100 次实验。研究者优化的对象从「模型」变成了「研究组织的代码」。

## 行业痛点 (Why)
自动研究（automated research）此前要么是「Agent 随便改代码」导致 diff 不可读、结果不可比，要么是把预算/指标写死在脚本里使实验相互不可比较。同时研究者缺少一个「可迭代的抽象层」——你今天调的是超参，明天想调的是研究策略本身，但两者混在同一份代码里。

## 旧范式 vs 新范式
- **旧做法**：Researcher-as-Coder：研究者亲手写/改 Python 训练代码，Agent 只是补全工具；自动化 = 跑 grid search。实验可比性靠 config 管理，研究策略（先试什么、失败后怎么转向）留在人的脑子里。
- **新做法**：Program-as-Research-Org：把研究组织本身写成人类可编辑的 Markdown（program.md），把实现面收窄到一个文件（train.py）交给 Agent，用固定 wall-clock 预算（5 分钟）+ 与词表无关的指标（val_bpb）保证「无论 Agent 改了什么，实验都可比」。人类的迭代对象升维到「研究策略」层，Agent 的迭代对象是「实现」层，二者用文件权限物理隔离。

## 生产力影响 (How)
单卡 H100 一晚约 100 次实验（约 12 次/小时），早上拿到实验日志与（期望中）更好的模型。可读性与可比性由结构保证而非纪律保证：唯一可变文件使 diff 可审；固定时间预算使「改架构 / 改 batch / 改优化器」都落在同一比较基准上。副作用：结果只在你自己的平台内可比，跨平台不可比（作者明确承认这一权衡）。

## 采用成本
硬件门槛明确（单张 NVIDIA GPU，H100 实测；Mac 需用社区 fork）。工程成本低（uv sync + prepare.py + train.py 三步）。真正的成本是「愿意让出实现层控制权」——需要关闭 Agent 全部权限审核并信任 5 分钟预算的护栏。学习曲线：读懂 program.md 这一层抽象需要一点「把研究当组织设计」的思维转换。

## 核心线索
- GitHub：https://github.com/karpathy/autoresearch
- 来源：https://github.com/karpathy/autoresearch
- 发布时间：2026-12-06
