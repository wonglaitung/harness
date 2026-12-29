# Agent Sprite Forge — Measure-and-Mend Generation Pipeline + Paint-Role Routing（测量-修补式生成管线 / 画工分派）

## 技术定义 (What)
Agent Sprite Forge (ASF) 是一套面向 Claude Code / Codex / Grok / Antigravity 的 Agent 技能包，把「说一句话」变成可直接进引擎的 2D 游戏美术资产（角色、招式、地图、可玩网页游戏）。其核心不是「让模型画图」，而是把图像生成放进一条**测量-修补管线**：AI 只负责画，工具负责量（背景、像素网格、尺寸、颜色、时序、脚是否打滑），**只重画坏掉的那一张**，最后导出 PNG 序列/图集 + Aseprite + Godot 4 + Tiled + LDtk + 单个可玩 HTML。附加范式：**画工分派（Paint-Role Routing）**——同一份 sprite 由不同厂商的 AI 分工产出（Grok 的视频模型出动作，Codex 逐帧重画，Claude 负责导演与验收），并显式给出「只有 Codex / Grok / Antigravity 能单独画，Claude Code 会导演但不会画」的能力矩阵。

## 行业痛点 (Why)
1) 图像生成模型产出的「游戏美术」不能直接用：尺寸不齐、像素网格错位、背景不透明、帧间脚底打滑、颜色数超限，人工收尾成本高于重画；2) 一次性全量重生成既贵又不可控，坏 1 帧就重出 8 帧；3) 单一 AI 订阅不够用——导演能力与绘画能力在不同厂商手里，用户不知道该怎么分工；4) 缺少「AI 产出 → 引擎可用文件」的落地格式链路（用户拿到图还要手动切帧、对时序）。

## 旧范式 vs 新范式
- **旧做法**：「AI 生成游戏美术」= 拿图片模型出一张图，再人工在 Aseprite/Photoshop 里抠背景、对齐网格、切帧、调时序，最后手动导入 Godot。生成与工程规约是两件事，AI 只参与前半段且产出不可τώ直接使用。
- **新做法**：生成与规约合并成一条可验收的管线：Agent 规划尺寸/视角/动作 → 你用已有的 AI 订阅绘图 → **本地工具测量并修补**（背景、像素网格、尺寸、颜色、时序、脚底锚点）→ 只对不合格的那一张重新生成 → 直接导出引擎文件（Godot 4 / Aseprite / Tiled / LDtk / HTML 可玩页）。同时把「谁能画、谁能导演」做成显式矩阵，允许多厂商 AI 协作完成一份 sprite（Grok 出动作、Codex 重画、Claude 导演）。

## 生产力影响 (How)
把「AI 画了张好看的图」推进到「AI 交付可进引擎的资产」。README 给出实测：Codex 单独完成一次踢击+跑步 = 6 张图 13 分钟；Grok = 3 段视频 22 分钟；Claude+Codex = 12 张图 101 分钟；三机组合（推荐）= 13 张图 + 2 段视频 65 分钟。也就是开发者可以在**小时级**拿到 8 方向行走、可变形的物件、可玩 HD-2D 战斗演示（每个演示是单个 HTML 文件），而非天级。工具链要求只需 pip（numpy/Pillow/scipy）+ 可选 ffmpeg/Blender。

## 采用成本
低-中。安装：Claude Code 一条 plugin marketplace add/install 命令，或 git clone + requirements.txt + tools/install_skills.py；依赖 numpy/Pillow/scipy（可选 ffmpeg 5.1+ 出剪辑、Blender 4.2+ 出 HD-2D）。**不需要 API key**（复用你已有的 AI 订阅）。学习曲线主要在「提示词写法」与「验收」（README 明确提醒：手和脸要自己看，工具判断不了）。

## 核心线索
- GitHub：https://github.com/0x0funky/agent-sprite-forge
- 来源：https://github.com/0x0funky/agent-sprite-forge
- 发布时间：2026-12-29
