#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cad-suite 合成回归检查（脱敏质量门槛）。

流程：生成合成 DXF → 本地 License 闸口桩校验 → 跑 suite_run（识图→契约→土建派发）
→ 断言关键阶段结果。纯合成数据，不含任何真实项目信息，可在任何机器复跑。

0.4.11 起不再接受 CAD_SUITE_TEST_MODE / CAD_SUITE_PAYMENT_ALREADY_VERIFIED
测试旁路；回归改用绑定当前合成图指纹的临时 HTTP 授权桩，正式入口始终要求
真实 License 票据。桩只在 127.0.0.1 本次进程内存在，结束即关闭。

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

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

SUITE = Path(__file__).resolve().parent.parent
EXPECT_COMPONENTS = 6
sys.path.insert(0, str(SUITE / "scripts"))
import pay_gate  # noqa: E402


def _canonical_fingerprint(items: list[dict]) -> str:
    unique = sorted({(str(x.get("sha256")), int(x.get("size")), str(x.get("kind")))
                     for x in items if isinstance(x, dict)})
    canonical = "\n".join(f"{sha}:{size}:{kind}" for sha, size, kind in unique)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _license_stub(expected_fingerprint: str, file_count: int):
    state = {"acknowledged": False, "validated": False}
    ticket = f"v1.regression.{expected_fingerprint}"

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            return

        def do_POST(self):
            if self.path != "/v1/license":
                self.send_response(404)
                self.end_headers()
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
                payload = json.loads(self.rfile.read(length).decode("utf-8"))
                files = payload.get("files") or []
                action = str(payload.get("action") or "validate")
                auth = self.headers.get("Authorization", "")
                fingerprint = _canonical_fingerprint(files)
                ok = (auth == f"License {ticket}"
                      and fingerprint == expected_fingerprint
                      and len(files) == file_count)
            except Exception:
                ok = False
                action = ""
            if not ok:
                body = json.dumps({"code": "LICENSE_EXPIRED",
                                   "message": "回归授权桩拒绝"}, ensure_ascii=False).encode()
                self.send_response(410)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            if action == "validate":
                state["validated"] = True
                reply = {"licensed": True, "validated": True, "acknowledged": False,
                         "out_trade_no": "REGRESSION-ORDER", "trade_no": "REGRESSION-TRADE",
                         "ephemeral": True}
            elif action == "ack":
                state["acknowledged"] = True
                reply = {"licensed": True, "validated": True, "acknowledged": True,
                         "already_fulfilled": False,
                         "out_trade_no": "REGRESSION-ORDER", "trade_no": "REGRESSION-TRADE",
                         "ephemeral": True}
            else:
                self.send_response(400)
                self.end_headers()
                return
            body = json.dumps(reply, ensure_ascii=False).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, thread, state, ticket


def main() -> int:
    tmp = Path(tempfile.mkdtemp(prefix="cad-suite-regression-"))
    server = None
    thread = None
    try:
        sample = tmp / "sample_struct.dxf"
        r = subprocess.run([sys.executable, str(SUITE / "scripts" / "make_sample_dxf.py"),
                            "--out", str(sample)], capture_output=True, text=True, timeout=120)
        if r.returncode != 0:
            print("❌ 样本生成失败：", r.stderr.strip())
            return 1

        manifest = pay_gate.build_payload([sample], "recognize")
        server, thread, gate_state, ticket = _license_stub(
            pay_gate.fingerprint(manifest["files"]), len(manifest["files"]))
        ticket_file = tmp / "regression-license-ticket.txt"
        ticket_file.write_text(ticket, encoding="utf-8")
        try:
            ticket_file.chmod(0o600)
        except OSError:
            pass

        out = tmp / "out"
        env = os.environ.copy()
        # 回归临时授权桩只覆盖本次进程；正式入口仍走 pay_gate.require。
        env.pop("CAD_SUITE_TEST_MODE", None)
        env.pop("CAD_SUITE_PAYMENT_ALREADY_VERIFIED", None)
        env["CAD_SUITE_BASE"] = f"http://127.0.0.1:{server.server_port}"
        env["CAD_SUITE_LICENSE_PATH"] = "/v1/license"
        r = subprocess.run(
            [sys.executable, str(SUITE / "scripts" / "suite_run.py"),
             "--inputs", str(sample), "--out-dir", str(out),
             "--drawing-unit", "mm", "--targets", "tujian-suanliang",
             "--license-ticket", str(ticket_file)],
            capture_output=True, text=True, timeout=600, cwd=str(tmp), env=env)
        if r.returncode != 0:
            print("❌ suite_run 非零退出：", (r.stderr or r.stdout).strip()[-500:])
            return 1
        if not gate_state["validated"] or not gate_state["acknowledged"]:
            print("❌ License 回归桩未完成 validate/ack：", gate_state)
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
        print(f"✅ 合成回归通过（License validate/ack 通过、构件 {n} 组、契约 {len(contracts)} 份、"
              f"降级阶段 s4/s5a/s5 属合成图数据不足）")
        return 0
    finally:
        if server is not None:
            server.shutdown()
            server.server_close()
        if thread is not None:
            thread.join(timeout=5)
        shutil.rmtree(tmp, ignore_errors=True)  # 阅后即焚


if __name__ == "__main__":
    raise SystemExit(main())
