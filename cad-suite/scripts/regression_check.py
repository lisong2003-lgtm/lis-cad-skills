#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cad-suite 合成回归检查（脱敏质量门槛）。

流程：生成合成 DXF → 跑 suite_run（识图→契约→土建派发）→ 断言关键阶段结果。
纯合成数据，不含任何真实项目信息，可在任何机器复跑。

基线（0.4.2 定档）：
  s1a-scan      ok        解图 1/1
  s1b-interpret ok        structural 产物 1 份
  s1c-contract  ok        契约 1/1
  s3-aggregate  ok        构件 6 组
  s5a/s5/s4     允许 degraded/skipped（合成图无建筑图与梁图框密度，属数据不足）

用法：
  python3 scripts/regression_check.py            # 跑回归，非 0 退出码即失败
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SUITE = Path(__file__).resolve().parent.parent
EXPECT_COMPONENTS = 6


def main() -> int:
    tmp = Path(tempfile.mkdtemp(prefix="cad-suite-regression-"))
    try:
        sample = tmp / "sample_struct.dxf"
        r = subprocess.run([sys.executable, str(SUITE / "scripts" / "make_sample_dxf.py"),
                            "--out", str(sample)], capture_output=True, text=True, timeout=120)
        if r.returncode != 0:
            print("❌ 样本生成失败：", r.stderr.strip())
            return 1

        out = tmp / "out"
        r = subprocess.run(
            [sys.executable, str(SUITE / "scripts" / "suite_run.py"),
             "--inputs", str(sample), "--out-dir", str(out),
             "--drawing-unit", "mm", "--targets", "tujian-suanliang"],
            capture_output=True, text=True, timeout=600, cwd=str(tmp))
        if r.returncode != 0:
            print("❌ suite_run 非零退出：", (r.stderr or r.stdout).strip()[-500:])
            return 1

        report = (out / "SUITE-REPORT.md").read_text(encoding="utf-8")

        def stage(name: str) -> str:
            m = re.search(rf"\|\s*{re.escape(name)}\s*\|\s*(\w+)", report)
            return m.group(1) if m else "missing"

        checks = {
            "s1a-scan": "ok",
            "s1b-interpret": "ok",
            "s1c-contract": "ok",
            "s3-aggregate": "ok",
        }
        bad = [f"{k}={stage(k)}（期望 {v}）" for k, v in checks.items() if stage(k) != v]

        m = re.search(r"构件归并\s*(\d+)\s*组", report)
        n = int(m.group(1)) if m else -1
        if n != EXPECT_COMPONENTS:
            bad.append(f"构件 {n} 组（期望 {EXPECT_COMPONENTS}）")

        contracts = list((out / "contracts").glob("*.contract.json"))
        if not contracts:
            bad.append("无契约产物")
        else:
            c = json.loads(contracts[0].read_text(encoding="utf-8"))
            if not c.get("coordinate_unit"):
                bad.append("契约缺 coordinate_unit")

        if bad:
            print("❌ 回归未达标：")
            for b in bad:
                print("  -", b)
            return 1
        print(f"✅ 合成回归通过（构件 {n} 组、契约 {len(contracts)} 份、"
              f"降级阶段 s4/s5a/s5 属合成图数据不足）")
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)  # 阅后即焚


if __name__ == "__main__":
    raise SystemExit(main())
