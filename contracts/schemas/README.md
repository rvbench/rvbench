# contracts/schemas

suite 定义与结果文档的 JSON Schema 正本。JSON Schema Draft 2020-12。

| 文件 | `$id` | 覆盖的文档 |
|---|---|---|
| `spec.schema.json` | `urn:rvbench:spec:2.1.0` | 公开评测集定义 `spec.json`，接受 `schema_version` 2.0.0 / 2.1.0 |
| `spec.hidden.schema.json` | `urn:rvbench:spec-hidden:1.0.0` | 隐藏用例定义 `spec.hidden.json`，禁止出现算子定义 |
| `eval_results.schema.json` | `urn:rvbench:eval-results:1.1.0` | 评测结果 `eval_results.json`，兼容 1.0.0 |
| `baseline_results.schema.json` | `urn:rvbench:baseline-results:1.0.0` | 历史基准测量 `baseline-results.json` |
| `job_result.schema.json` | `urn:rvbench:job-result:1.0.0` | **L1** 不可变存证 `result.json`（`schema_version` = `rvbench-result/1.0`） |
| `job_report.schema.json` | `urn:rvbench:job-report:1.0.0` | **L2** 结构化分析报告 `report.json`（`rvbench-report/1.0`） |
| `trace_manifest.schema.json` | `urn:rvbench:trace-manifest:1.0.0` | **L4** 剖析包清单 `trace/trace-manifest.json`（`rvbench-trace/1.0`） |

## 四级反馈（L1/L2/L4）的三条硬约束

1. **口径唯一**：延迟统计只有 `median` 这一个规范名。L1 的 `candidate_ms` 用 `additionalProperties: false` 直接拒绝 `p50` 之类别名；L2 只投影 L1。
2. **缺席协议化**：`status: "ok" | "unavailable" | "unsupported"` + `reason` + `value: null`。`status != ok` 却给出数值会被 schema 拒掉（见 `fixtures/job_result.bad.zero-for-unsupported.json`）。
3. **`trace` 不外流**：L1 只留布尔标记 `trace_recorded_on_worker` 与 `trace_profile`；L2 的 `performance.trace_included` 恒为 `false`；L4 只落 Worker 本地磁盘。

回归：`python tools/check_feedback_schemas.py`（元校验 + 关键不变量 + 正反例，fixture 在 `contracts/schemas/fixtures/`）。

Schema 只约束结构与类型；跨字段语义（工作量身份、摘要绑定、状态机）在 `cli/src/` 里校验。两边都过才算合同通过。

## 谁消费它

| 消费方 | 方式 |
|---|---|
| `cli/src/lib.rs` `schema_errors` | `include_str!` 编译期嵌入，按 kind 取用，运行时不读盘 |
| `rvbench-cli validate` | `-- spec` / `hidden` / `results` / `baseline-results` 四种模式 |
| `examples/**/*.json` | 顶层 `$schema` 相对路径指向本目录（深度：`../../contracts/schemas/`） |
| manager 与 worker | 经 `rvbench-protocol` 复用同一套校验器 |

```sh
cargo run -p rvbench-cli --locked -- validate spec examples/hello-world/spec.json
cargo run -p rvbench-cli --locked -- validate results examples/hello-world/eval_results.json --spec examples/hello-world/spec.json
```

## 变更规则

1. 结构变化必须升版本：公开 spec 用 2.1.0 这类次版本，结果格式用独立 `$id`。旧版本定义继续有效，消费者拒绝未知版本。
2. 字段只增不删，除非同时升主版本并同步 `docs/specs/` 的格式说明。
3. 校验器行为由 `cli/tests/parity.rs` 的 110 组回归样本锁定（fixture 在 `cli/tests/fixtures/contracts.json`），改 Schema 后必须重跑。
4. 隐藏用例的 Schema 与公开集合分开，避免把算子定义漏进 `spec.hidden.json`。

## 移动过路径

`2026-10-19` 由仓根 `schemas/` 迁到 `contracts/schemas/`。`examples/**` 的 `$schema` 相对路径已同步改为 `../../contracts/schemas/`。
