#!/usr/bin/env python3
"""从唯一正本 rvbench-worker-core/crates/worker-contract/openapi.json 单向同步只读镜像。

用法：
    python tools/sync_contract.py [rvbench-worker-core 路径]

默认按 参数 → RVBENCH_WORKER_CORE_ROOT → 同级 ../rvbench-worker-core 定位正本。
本脚本把正本（LF 归一化后）单向复制到：
  - rvbench/contracts/api/openapi.json（主仓只读镜像）
  - ../rvbench-cli/contracts/api/openapi.json（若同级存在 rvbench-cli 检出）
不反向改写正本。
"""

from __future__ import annotations

import hashlib
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MIRROR_MAIN = ROOT / "contracts" / "api" / "openapi.json"
CONTRACT_REL = Path("crates") / "worker-contract" / "openapi.json"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def worker_core_root() -> Path | None:
    """按参数 → 环境变量 → 同级目录的顺序定位唯一正本仓 rvbench-worker-core。"""
    if len(sys.argv) > 1:
        candidate = Path(sys.argv[1])
        return candidate if candidate.is_dir() else None
    env = os.environ.get("RVBENCH_WORKER_CORE_ROOT") or os.environ.get("RVBENCH_PROTOCOL_ROOT")
    if env:
        candidate = Path(env)
        return candidate if candidate.is_dir() else None
    for parent in ROOT.parents:
        candidate = parent / "rvbench-worker-core"
        if (candidate / CONTRACT_REL).is_file():
            return candidate
    return None


def main() -> int:
    core = worker_core_root()
    if core is None:
        print(
            "找不到唯一正本仓 rvbench-worker-core；传入路径或设置 RVBENCH_WORKER_CORE_ROOT，例如：\n"
            "  python tools/sync_contract.py ../rvbench-worker-core",
            file=sys.stderr,
        )
        return 1
    source = core / CONTRACT_REL
    if not source.is_file():
        print(f"正本缺失：{source}", file=sys.stderr)
        return 1

    payload = source.read_bytes()
    if b"\r\n" in payload:
        print(f"正本包含 CRLF，请先归一化为 LF：{source}", file=sys.stderr)
        return 1

    targets = [MIRROR_MAIN]
    cli_mirror = core.parent / "rvbench-cli" / "contracts" / "api" / "openapi.json"
    if cli_mirror.parent.is_dir():
        targets.append(cli_mirror)

    source_digest = digest(source)
    print(f"source  {source}  {source_digest}")
    ok = True
    for target in targets:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(payload)
        target_digest = digest(target)
        matched = target_digest == source_digest
        ok = ok and matched
        print(f"mirror  {target}  {target_digest}  {'ok' if matched else 'mismatch'}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
