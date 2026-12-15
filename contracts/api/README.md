# contracts/api

控制面 wire 合同的**只读镜像**（唯一正本在 `rvbench-worker-core`）。

| 文件 | 地位 |
|---|---|
| `openapi.json` | 唯一正本 `rvbench-worker-core/crates/worker-contract/openapi.json`（OpenAPI 3.1.0，`info.version` = `v0.1.0-alpha.0`）的只读镜像，无 `paths`（`WorkerRegistration.protocol_version` 仅允许 `v0.1.0-alpha.0`） |
| `worker-openapi.yaml` | 唯一正本 `rvbench-worker-core/crates/worker-contract/worker-openapi.yaml`（OpenAPI 3.1.0，`v0.1.0-alpha.0`）的只读镜像，定义 Worker 14 条业务/反馈/可观测 HTTP 路由（不含 `/flags/*` 与 `/ui`） |

> **正本归属（alpha 冻结拍板 U1，2026-12-14）**：
> 控制面 wire 合同的唯一正本（SSOT）为 `rvbench-worker-core/crates/worker-contract/openapi.json`。本目录下的 `openapi.json` 与 `rvbench-cli/contracts/api/openapi.json` 均为单向同步的只读镜像，禁止在本仓或 CLI 仓直接手改。

里面只有模型，没有端点。HTTP 路径属于各服务自己的 OpenAPI（如 `rvbench-official-manager/contract/openapi.yaml`），它们通过 raw URL `$ref` 直接引用正本。

## 谁消费它

| 消费方 | 方式 |
|---|---|
| [`rvbench-worker-core`](https://github.com/rvbench/rvbench-worker-core) | **唯一正本**：`crates/worker-contract/openapi.json`；`openapi-to-rust` 输入，`SPEC` 常量编译期嵌入 |
| `rvbench-official-manager` 仓 `contract/openapi.yaml` | raw URL `$ref` 指向 `rvbench-worker-core` 的 `main` 正本 |
| `rvbench` 仓 `contracts/api/openapi.json`（本文件） | 只读镜像，供总仓查阅与兼容既有工具 |
| `rvbench-cli` 仓 `contracts/api/openapi.json` | 只读镜像，`tests/contracts.rs` 与 `rvbench-protocol::SPEC` 逐字节比对 |

正本引用地址：

```
https://raw.githubusercontent.com/rvbench/rvbench-worker-core/main/crates/worker-contract/openapi.json
```

## 变更流程

```sh
# 1. 在唯一正本仓修改 wire 契约
$EDITOR ../rvbench-worker-core/crates/worker-contract/openapi.json

# 2. 在正本仓重新生成类型并测试
cd ../rvbench-worker-core && openapi-to-rust generate -c crates/worker-contract/codegen.toml
cargo test -p rvbench-worker-contract

# 3. 单向同步只读镜像到主仓与 rvbench-cli
python tools/sync_contract.py
```

任何 wire 变更先落到 `rvbench-worker-core/crates/worker-contract/openapi.json`，再单向同步镜像、升下游 rev 并回归。

## 历史路径迁移记录

- `2026-10-19`：由 `rvbench/contracts/openapi.json` 迁至 `rvbench/contracts/api/openapi.json`。
- `2026-12-14`（alpha 冻结 U1）：正式确立 `rvbench-worker-core/crates/worker-contract/openapi.json` 为唯一正本，本文件收敛为 `1.5.0` 只读镜像，同步更新 `rvbench-official-manager/contract/openapi.yaml` 全部外部 `$ref`。
