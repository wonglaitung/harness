# 治理块（Governance）Java 实现

> 对应 Python SDK 设计稿 `packages/sdk/docs/21-hkma-agentic-governance.md` 的 P0 范围。
> 目标：抓 AI 的**程序性偏离**（跳步、越权、越界、超限），不覆盖语义性偏离。

## 1. 开启方式

```java
HarnessConfig config = HarnessConfig.builder()
    .strict(true)                              // 默认 false
    .governanceAgentId("credit-paper-assembler")
    .build();

AgentHarness agent = AgentHarness.builder()
    .config(config)
    .llmClient(llmClient)
    .build();
```

环境变量：`HARNESS_STRICT=true`、`HARNESS_GOVERNANCE_AGENT_ID=...`。

strict 下：

- 技能 frontmatter 必须有 `governance` 块，且 `agent_id` 与部署身份一致；
- 解析/校验失败、工具未注册、`capability`/`idempotent` 未声明或与治理块不一致 → **拒绝启动**。

## 2. 模块

`harness-sdk-governance`（`com.harness.governance`）：

| 类 | 作用 |
|---|---|
| `GovernanceParser` | 把 `Skill.governance()` 的 Map 解析成 `GovernanceBlock`，未知字段拒绝 |
| `GovernanceValidator` | 规则 1-13、20-29 的结构/治理校验；表达式规则 14/15/17/18 |
| `PolicyCompiler` / `PolicySnapshot` | 多块合成：工具交集、限额最严、审批并集、步骤链各自保留 |
| `GovernanceAssembler` | 选择匹配 `agent_id` 的块并编译；工具代码声明交叉校验 |
| `RunContext` | step 游标、完成/跳过、outputs、计数、信号 |
| `GovernanceGateway` | 运行期判定：Kill Switch、白名单、审批、限额、约束、路径/主机、步骤、重入 |
| `ExpressionEvaluator` | GHA 子集表达式求值（steps/env） |
| `ApprovalManager` | 文件审批队列，绑定 `agent_id + tool + args_hash` |
| `ControlPlane` | 文件 Kill Switch（active/suspended/revoked） |
| `GovernanceEventLog` | JSONL 判定/结果/信号事件，默认保留 30 天 |
| `GovernanceCli` | `check/approve/reject/suspend/resume/status/init` |

## 3. 状态文件

根目录默认 `~/.harness`，可用 `-Dharness.governance.dir=...` 覆盖：

```
~/.harness/
├── control/<agent_id>.json        # Kill Switch（缺失=active，损坏=suspended）
├── approvals/<request_id>.json    # 审批请求
└── audit/governance/<yyyyMMdd>/<pid>.jsonl
```

## 4. 运行期判定顺序

1. Kill Switch 状态（非 active → 拒绝）
2. 工具白名单
3. 审批（`payment`/`destructive` 强制；`write` 由 `approval_required_for` 声明）
4. 业务约束（必填/枚举/区间/金额/deny_paths/每工具次数）
5. 路径/主机范围（`allowed_paths` / `allowed_hosts`）
6. 全局限额（次数/分钟）
7. 步骤游标（跳步拒绝、已完成 step 按幂等性重入、shared tool 放行）
8. 条件步骤（`if` 为假 → 标记 skipped 并前进；求值失败 → `guard_unresolved` + skip）

工具结果成功后，按 `outputs` 声明从 `metadata` / `content_json` 提取事实，写入 step outputs，供后续 `if` 使用。

## 5. 表达式支持

允许：`steps.<id>.outputs|outcome|conclusion`、`env.<name>`、`! && || == != < <= > >=`、
`contains/startsWith/endsWith/format/join/toJSON/fromJSON/success/failure/always/cancelled`。

禁止：`github/secrets/matrix/runner/needs/jobs/inputs/vars`、`hashFiles`。
要求整体 `${{ ... }}` 包裹；裸 `!` 开头必须加引号。

## 6. CLI

```bash
java -cp harness-sdk-all.jar com.harness.governance.GovernanceCli check skill.md --agent-id a
java -cp ... GovernanceCli approve <request-id> --actor ops
java -cp ... GovernanceCli suspend agent-x --reason maintenance
java -cp ... GovernanceCli status agent-x
java -cp ... GovernanceCli init skill.md --dry-run
```

## 7. 已知限制

- 表达式条件已支持求值/跳过；规则 19（汇聚点断言）与完整的分支 DAG 尚未实现。
- 审批为**非阻塞**：未批准时创建请求并拒绝本次调用；等待/超时轮询未实现。
- 已提供 `ReviewSink` 接口；默认未注入具体队列，需要复核的信号会记录 `review_unavailable` 事件。
- `snapshot/restore` 尚未在 Java SDK 实现。
- tool filter / systemPrompt / governance context 已改为按 run 传入；但 `stepBudget`、`circuitBreaker` 等仍是 loop 实例级，同一 harness 并发 run 仍不安全。
- `triggers.tools` 与 Python 一样尚未实现。
