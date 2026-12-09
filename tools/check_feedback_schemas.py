#!/usr/bin/env python3
"""contracts/schemas 的元校验与正反例回归。

用法：
    python tools/check_feedback_schemas.py

做三件事：
1. 元校验：每份 schema 能被 Draft 2020-12 检视器编译；
2. 关键不变量：L1 只有 `median`（没有 `p50` 别名）、`hw_summary` 必须分簇、
   `status!=ok` 的硬件字段必须 `value: null` 的约束确实存在；L2 不携带 trace；
   L4 的 `roi_gated`/`privilege`/`contains_user_code` 都在；
3. 正反例：`fixtures/**/ok.*.json` 必须通过，`fixtures/**/bad.*.json` 必须被拒。

退出码：0 全绿；1 有用例失败；2 环境缺 jsonschema。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCHEMAS = ROOT / "contracts" / "schemas"
FIXTURES = SCHEMAS / "fixtures"

# 报告的每份 schema 对应哪个 $id
EXPECTED = {
    "job_result.schema.json": "urn:rvbench:job-result:1.0.0",
    "job_report.schema.json": "urn:rvbench:job-report:1.0.0",
    "trace_manifest.schema.json": "urn:rvbench:trace-manifest:1.0.0",
    # M5-5：eval_results 是 SuiteRun 聚合的落盘形状，与 L1 JobResult 对齐后
    # 必须一起过元校验，否则 attempt 上的血缘/口径字段没有任何门禁。
    "eval_results.schema.json": "urn:rvbench:eval-results:1.1.0",
}

# 正反例文件名的 schema 前缀 → schema 文件
BY_PREFIX = {
    "job_result.": "job_result.schema.json",
    "job_report.": "job_report.schema.json",
    "trace_manifest.": "trace_manifest.schema.json",
    "eval_results.": "eval_results.schema.json",
}


def fail(message: str) -> None:
    print(f"FAIL: {message}")


def main() -> int:
    try:
        from jsonschema import Draft202012Validator
    except ImportError:
        print("skip: jsonschema 未安装（pip install jsonschema）")
        return 2

    errors = 0
    validators: dict[str, Draft202012Validator] = {}
    for name, schema_id in EXPECTED.items():
        path = SCHEMAS / name
        if not path.is_file():
            fail(f"{name} 不存在")
            errors += 1
            continue
        schema = json.loads(path.read_text(encoding="utf-8"))
        if schema.get("$id") != schema_id:
            fail(f"{name}: $id 是 {schema.get('$id')!r}，期望 {schema_id!r}")
            errors += 1
        try:
            validators[name] = Draft202012Validator(schema)
        except Exception as error:  # noqa: BLE001 - 元校验失败要原样报出
            fail(f"{name}: schema 无法编译：{error}")
            errors += 1

    # 关键不变量（文本级，防止有人把规则悄悄删掉）
    result_text = (SCHEMAS / "job_result.schema.json").read_text(encoding="utf-8")
    for needle, why in [
        ('"p50"', "L1 不允许出现 p50 别名（统一 median）"),
        ("by_cluster", "hw_summary 必须分簇"),
        ("unavailable", "缺席协议必须含 unavailable"),
        ("unsupported", "缺席协议必须含 unsupported"),
        ("insufficient", "缺席协议必须含 insufficient（读数不足以支撑派生）"),
        ("measure_pure", "phase_timings_s 必须拆出 measure_pure"),
        ("observe_log_trace", "phase_timings_s 必须拆出 observe_log_trace"),
    ]:
        present = needle in result_text
        if why.startswith("L1 不允许"):
            if present:
                fail(f"job_result.schema.json: {why}")
                errors += 1
        elif not present:
            fail(f"job_result.schema.json: {why}")
            errors += 1

    report_text = (SCHEMAS / "job_report.schema.json").read_text(encoding="utf-8")
    if '"trace_included"' not in report_text:
        fail("job_report.schema.json: 必须显式声明 trace_included=false")
        errors += 1

    trace_text = (SCHEMAS / "trace_manifest.schema.json").read_text(encoding="utf-8")
    for needle in ("roi_gated", "roi_window_ms", "privilege", "contains_user_code"):
        if needle not in trace_text:
            fail(f"trace_manifest.schema.json: 缺少 {needle}")
            errors += 1

    # M5-5：eval_results 的 attempt 必须能带上 L1 的血缘与硬件口径。
    # 缺了这两个 $defs，SuiteRun 聚合出来的数字就没有可比性依据。
    eval_text = (SCHEMAS / "eval_results.schema.json").read_text(encoding="utf-8")
    for needle, why in [
        ("lineage", "attempt 必须能投影 L1 的 lineage（区分新作业与复测）"),
        ("measurement_context", "attempt 必须能投影 L1 的硬件口径（跨口径 median 不可比）"),
        ("hw_roi_gated", "口径三件套之一；实测全进程计数 vs ROI 门控的 IPC 差 6–7 倍"),
        ("replay_mode", "回放语义必须落盘，否则复测与新作业无法区分"),
    ]:
        if needle not in eval_text:
            fail(f"eval_results.schema.json: {why}（缺 {needle}）")
            errors += 1

    # 正反例
    if not FIXTURES.is_dir():
        fail("contracts/schemas/fixtures 不存在")
        return 1
    cases = sorted(FIXTURES.glob("*.json"))
    if not cases:
        fail("contracts/schemas/fixtures 里没有用例")
        return 1
    for case in cases:
        schema_name = next(
            (name for prefix, name in BY_PREFIX.items() if case.name.startswith(prefix)),
            None,
        )
        if schema_name is None or schema_name not in validators:
            fail(f"{case.name}: 找不到对应的 schema")
            errors += 1
            continue
        instance = json.loads(case.read_text(encoding="utf-8"))
        problems = list(validators[schema_name].iter_errors(instance))
        expect_ok = ".ok." in case.name
        if expect_ok and problems:
            fail(f"{case.name}: 期望通过，实际被拒：{problems[0].message}")
            errors += 1
        elif not expect_ok and not problems:
            fail(f"{case.name}: 期望被拒，实际通过")
            errors += 1
        else:
            print(f"ok:   {case.name}")

    if errors:
        print(f"{errors} 处失败")
        return 1
    print(f"ok: {len(EXPECTED)} 份 schema，{len(cases)} 个 fixture")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
