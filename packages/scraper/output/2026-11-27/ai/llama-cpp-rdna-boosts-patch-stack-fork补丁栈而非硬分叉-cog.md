# llama-cpp-rdna-boosts — Patch-Stack Fork + Cognition-Sacrificing Optimization

## 新范式评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 概念创新 | ☆☆☆☆☆/5 | 同时给出一个**正向范式**和一个**反模式命名**：(1) 把「硬件特化推理引擎」从「硬分叉（hard fork）」改为「对 pinned commit 持续 re-apply 的最小补丁栈」——上游仍可升级，特化只以补丁形式存在；(2) 明确命名并批判一类新作弊优化——**Cognition-Sacrificing Optimization**：Strata 类引擎优先选用「已在 VRAM 里的专家」而非「本该被路由选中的专家」，即用改变模型**思考路径**来换 tok/s |
| 采用广度 | ☆☆☆/5 | 补丁栈项目本身小而专；但其描述的现象已形成生态：Strata / Basalt / RustingStrata / vllm-radiance 等「2026-11 推理引擎大爆发」，全部瞄准单一硬件子集 |
| 时间新鲜 | ☆☆☆☆☆/5 | 2026-11 当月爆发；博文 2026-11 发布 |
| 社区热度 | ☆☆☆☆/5 | Hacker News 303 points（「AMD-specific fork of llama.cpp」） |
| **总体判断** | ✅ | **新范式（维护范式 + 反模式命名）** |

## 技术定义 (What)

**Patch-Stack Fork**：不再是「fork 一个仓库然后逐渐漂移」。仓库只存放一组**最小补丁**（AMD/RDNA 特化改动），持续 re-apply 到 llama.cpp 的**固定 commit** 上。结果：上游的审慎工程（贡献需严格评审）仍可继承，特化部分保持可审计的薄层。附带的 prebuild 容器镜像（`ghcr.io/stew675/llama-cpp-rdna-boosts:server-rocm-10.1`）让部署变成一次 `podman pull`。

**Cognition-Sacrificing Optimization**：2026 年这批新引擎共同的三点特征——(1) 只针对特定模型/硬件子集；(2) 用前沿模型 vibe-code 整个引擎；(3) 全力追 tok/s。前两点本身还不算红旗，但第三点已经变味：优化对象从「硬件执行方式」滑向「模型怎么想」。典型案例是 Strata 优先 poll 驻留 VRAM 的专家，即使被推到 RAM/disk 的专家才是路由器正常选择——MoE 的稀疏路由被硬件布局反向劫持。

## 行业痛点 (Why)

- **通用引擎满足不了特化硬件**：llama.cpp / SGLang / vLLM 追求广兼容，对单卡（尤其 AMD RDNA / eGPU）不是最优。硬分叉能榨性能，但分叉后追不上上游，几个月就腐烂。
- **性能数字不可比**：这批新引擎「总在许诺月亮」，但不说明怎么做到的。当一个引擎报出 180B 模型跑在 16GB VRAM + 16GB RAM 上的惊人 tok/s，没人能判断它是否偷偷改了模型的决策。
- **评测缺口**：目前没有任何基准会检查「引擎是否改变了模型的专家选择」。质量退化只会在生产中被用户感知，而非在跑分里。

## 旧范式 vs 新范式

- **旧做法**：fork llama.cpp → 改 CUDA/ROCm kernel → 上游更新后手动 merge 大量冲突 → 长期停更。或者：直接用通用引擎，接受性能损失。
- **新做法**：**特化只以补丁存在**。上游 commit 是锚点，补丁集是可枚举的 diff，rebase 是常规操作。性能提升有了可审计的边界——「改了哪些 kernel」写在明面上，而不是藏在 vibe-code 的几千行里。
- **优化目标的界线也被重新划清**：改**执行**（kernel、量化、MTP、向量化）是合法的；改**决策**（专家路由、层跳过、token 预算）则是在卖一个不同的模型。

## 生产力影响 (How)

实测（AMD R9700 通过 eGPU，跑 Swift-1.5-Qwen3.8-27B Q6_K_L，开启 MTP）：

| 指标 | 之前 | 之后 |
|------|------|------|
| Prefill | ~700 t/s | ~1300 t/s（**+86%**）|
| Token 生成 | ~35 t/s | ~55 t/s（**+57%**）|

对个人开发者/单机部署，这是「免费换一张更好的卡」级别。更重要的是部署形态：一个 prebuild 镜像 + `--device /dev/kfd`，不需要搭 ROCm 工具链。

## 采用成本

- 极低：`podman pull` 预构建镜像即可，无需本地编译 ROCm。
- 若自行构建：需本地 ROCm 库。
- 心智成本：须接受「补丁集可能滞后上游若干 commit」，且改动文档由 Claude 生成、透明度有限（作者原话「it's all straight Claudish 😬」）。

## 采用案例

- **llama-cpp-rdna-boosts**：最小 AMD/RDNA 补丁栈 + 镜像分发，实测 +86% prefill / +57% tok/s。
- **vllm-radiance**：同类思路作用于 vLLM（AMD 补丁），但构建步骤繁重，被作者判定为「对单机单开发者过度工程」而放弃——反面印证补丁栈的薄度才是关键。
- **Strata / Basalt / RustingStrata**：硬分支路线，性能亮眼但优化含义不明，构成反模式样本。

## 风险/局限

- **补丁腐化**：上游 commit 是活的，补丁栈需要持续 re-apply，维护者停手即失效。
- **可审计性依赖文档质量**：若补丁说明由 LLM 生成且不精确，「透明度」会打折扣。
- **反模式的检测手段缺失**：目前只能靠个别博主手工发现。需要类似「engine-equivalence check」的基准——固定模型与 prompt，比较引擎输出分布，而不只比 tok/s。
- **适用范围**：只对单卡/消费级 AMD 有显著价值；数据中心多卡场景仍应走 vLLM/SGLang。

## 核心线索

- 项目：https://github.com/stew675/llama-cpp-rdna-boosts
- 镜像：`ghcr.io/stew675/llama-cpp-rdna-boosts:server-rocm-10.1`
- 原始分析（含反模式命名）：https://devnull.land/amd-specific-llama-cpp
- 首发来源：Hacker News 303 points
- 发布时间：2026-11
- 当前状态：活跃（持续 re-apply 到新 llama.cpp 版本）
