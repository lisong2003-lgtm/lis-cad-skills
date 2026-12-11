#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cad-suite 本地正式识图收费闸口。

设计口径：
- 正式识图、批量识图、跨图核对、碰撞候选和专业派发必须先从服务端取得 License 票据；
- 闸口只发送文件类型、大小、SHA-256 和张数，不发送文件名、路径或图纸字节；
- 校验失败关闭闸口，不把“没验票”写成通过；
- 票据过期、张数/指纹不一致、订单已履约都拒绝；
- 这是入口收费闸口，不是 DRM；源码级破解防护不在承诺范围内。

Node 的 pay-driver.mjs 与这里共用 CAD_SUITE_STATE_DIR。默认状态目录为
~/.cad-suite/pay-state，票据文件权限强制为 0600。
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Iterable

LICENSE_EXT = {".dwg", ".dxf", ".dwt", ".pdf", ".json"}
OPERATIONS = {"recognize", "batch", "cross-check", "clash", "dispatch"}
BASE = os.environ.get("CAD_SUITE_BASE", "https://43-132-217-234.sslip.io").rstrip("/")


class GateError(RuntimeError):
    """闸口拒绝；exit_code 为 CLI 返回码。"""

    def __init__(self, message: str, exit_code: int = 2, details: dict | None = None):
        super().__init__(message)
        self.exit_code = exit_code
        self.details = details or {}


def state_dir() -> Path:
    path = Path(os.environ.get("CAD_SUITE_STATE_DIR") or (Path.home() / ".cad-suite" / "pay-state"))
    path.mkdir(parents=True, exist_ok=True)
    try:
        path.chmod(0o700)
    except OSError:
        pass
    return path


def meta_path() -> Path:
    return state_dir() / "meta.json"


def _kind(path: Path) -> str:
    suffix = path.suffix.lower()
    return suffix if suffix in LICENSE_EXT else ""


def expand_inputs(inputs: Iterable[str | Path]) -> list[Path]:
    """把文件/目录展开为受支持的输入文件，供本地闸口计数。"""
    found: list[Path] = []
    for raw in inputs:
        path = Path(raw)
        if path.is_dir():
            for child in path.rglob("*"):
                if child.is_file() and _kind(child):
                    found.append(child)
        elif path.is_file() and _kind(path):
            found.append(path)
        else:
            raise GateError(f"输入不存在或不是支持的图纸/产物：{raw}", 2)
    # 相同路径只算一次；内容相同的不同路径仍由 fingerprint 去重
    return sorted(set(p.resolve() for p in found), key=lambda p: str(p).lower())


def file_descriptors(paths: Iterable[Path]) -> list[dict]:
    """只生成服务端需要的元数据，不含文件名或路径。"""
    items: list[dict] = []
    for path in paths:
        kind = _kind(path)
        if not kind:
            raise GateError(f"不支持的文件类型：{path.suffix or '(无扩展名)'}", 2)
        try:
            stat = path.stat()
            h = hashlib.sha256()
            with path.open("rb") as fh:
                for chunk in iter(lambda: fh.read(1024 * 1024), b""):
                    h.update(chunk)
        except OSError as exc:
            raise GateError(f"读取输入失败：{path.name}（{exc}）", 2) from exc
        items.append({"kind": kind, "size": stat.st_size, "sha256": h.hexdigest()})
    # 服务端按 sha:size:kind 排序并去重；本地使用完全相同的规则。
    unique = {(x["sha256"], x["size"], x["kind"]) for x in items}
    ordered = sorted(unique)
    return [{"kind": kind, "size": size, "sha256": sha} for sha, size, kind in ordered]


def fingerprint(items: list[dict]) -> str:
    canonical = "\n".join(f"{x['sha256']}:{x['size']}:{x['kind']}" for x in items)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def build_payload(inputs: Iterable[str | Path], operation: str = "recognize") -> dict:
    if operation not in OPERATIONS:
        raise GateError(f"operation 必须是：{', '.join(sorted(OPERATIONS))}", 2)
    files = file_descriptors(expand_inputs(inputs))
    if not files:
        raise GateError("没有可计费的输入文件", 2)
    return {"operation": operation, "files": files}


def _post(payload: dict, headers: dict[str, str] | None = None) -> tuple[int, dict, dict[str, str]]:
    url = BASE + (os.environ.get("CAD_SUITE_LICENSE_PATH", "/v1/license"))
    body = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    hdr = {"Content-Type": "application/json", "Accept": "application/json", **(headers or {})}
    req = urllib.request.Request(url, data=body, headers=hdr, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = resp.read()
            headers_out = {k.lower(): v for k, v in resp.headers.items()}
            try:
                data = json.loads(raw.decode("utf-8")) if raw else {}
            except Exception:
                data = {"raw": raw.decode("utf-8", "ignore")}
            return resp.status, data, headers_out
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        try:
            data = json.loads(raw.decode("utf-8")) if raw else {}
        except Exception:
            data = {"raw": raw.decode("utf-8", "ignore")}
        return exc.code, data, {k.lower(): v for k, v in exc.headers.items()}
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise GateError(f"无法连接授权服务：{exc}", 3) from exc


def decode_bill(headers: dict[str, str]) -> dict:
    value = headers.get("payment-needed", "")
    if not value:
        return {}
    try:
        padded = value + "=" * (-len(value) % 4)
        return json.loads(base64.urlsafe_b64decode(padded.encode("ascii")).decode("utf-8"))
    except Exception:
        return {}


def probed_bill(inputs: Iterable[str | Path], operation: str = "recognize") -> dict:
    payload = build_payload(inputs, operation)
    status, data, headers = _post(payload)
    if status != 402:
        # 已有票据时 probe 仍不是取票动作；要求显式 validate，避免误把 200 当成已授权。
        raise GateError(f"授权服务返回 {status}，预期 402 账单", 3, data)
    bill = decode_bill(headers)
    return {
        "payload": payload,
        "out_trade_no": data.get("out_trade_no") or bill.get("protocol", {}).get("out_trade_no", ""),
        "amount": data.get("amount") or bill.get("protocol", {}).get("amount", ""),
        "pay_before": bill.get("protocol", {}).get("pay_before", ""),
        "payment_needed": headers.get("payment-needed", ""),
        "file_count": len(payload["files"]),
    }


def _load_ticket(ticket: str | None = None) -> str:
    if ticket:
        p = Path(ticket)
        if p.is_file():
            text = p.read_text(encoding="utf-8").strip()
            try:
                obj = json.loads(text)
                ticket = str(obj.get("licenseTicket") or obj.get("license_ticket") or "")
            except Exception:
                ticket = text
        if ticket.startswith("v1."):
            return ticket
        raise GateError("票据文件为空或格式不是 v1.ticket", 2)
    p = meta_path()
    if not p.is_file():
        raise GateError("缺少本地授权票据；先执行 node scripts/pay-driver.mjs license-complete 生成票据", 2)
    try:
        obj = json.loads(p.read_text(encoding="utf-8"))
        value = str(obj.get("licenseTicket") or obj.get("license_ticket") or "")
    except Exception as exc:
        raise GateError("本地授权状态 JSON 无效", 2) from exc
    if not value.startswith("v1."):
        raise GateError("本地授权状态没有可用票据", 2)
    return value


def validate(inputs: Iterable[str | Path], ticket: str | None = None,
             operation: str = "recognize") -> dict:
    payload = build_payload(inputs, operation)
    value = _load_ticket(ticket)
    status, data, headers = _post(
        {**payload, "action": "validate"},
        {"Authorization": f"License {value}"},
    )
    if status != 200 or not data.get("validated"):
        raise GateError(
            f"授权校验失败（HTTP {status}）：{data.get('message') or data.get('code') or '票据无效'}",
            2, data,
        )
    return {"payload": payload, "ticket": value, "result": data,
            "validation": headers.get("license-validation", "")}


def acknowledge(inputs: Iterable[str | Path], ticket: str | None = None,
                operation: str = "recognize") -> dict:
    payload = build_payload(inputs, operation)
    value = _load_ticket(ticket)
    status, data, headers = _post(
        {**payload, "action": "ack"},
        {"Authorization": f"License {value}"},
    )
    if status != 200 or not data.get("acknowledged"):
        raise GateError(
            f"履约确认失败（HTTP {status}）：{data.get('message') or data.get('code') or '订单不可确认'}",
            2, data,
        )
    return {"payload": payload, "ticket": value, "result": data,
            "validation": headers.get("license-validation", "")}


def require(inputs: Iterable[str | Path], ticket: str | None = None,
            operation: str = "recognize") -> dict:
    """正式流程前置闸口；失败直接抛出 GateError，调用方不得继续执行。"""
    return validate(inputs, ticket=ticket, operation=operation)


def _write_state(result: dict, amount: str = "", out_trade_no: str = "") -> None:
    p = meta_path()
    state = {
        "version": 1,
        "outTradeNo": out_trade_no or result.get("out_trade_no", ""),
        "amount": amount,
        "licenseTicket": result.get("ticket", ""),
        "payload": result.get("payload", {}),
        "validated": bool(result.get("result", {}).get("validated")),
    }
    p.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    try:
        p.chmod(0o600)
    except OSError:
        pass


def _cli() -> int:
    ap = argparse.ArgumentParser(description="cad-suite 本地正式识图收费闸口")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("manifest", "probe", "validate", "require", "ack"):
        p = sub.add_parser(name)
        p.add_argument("--files", nargs="+", required=True, help="图纸/产物路径或目录")
        p.add_argument("--ticket", help="票据文件；不填则读取 CAD_SUITE_STATE_DIR/meta.json")
        p.add_argument("--operation", default="recognize", choices=sorted(OPERATIONS))
    args = ap.parse_args()
    try:
        if args.cmd == "manifest":
            payload = build_payload(args.files, args.operation)
            print(json.dumps({"operation": args.operation, "file_count": len(payload["files"]),
                              "fingerprint": fingerprint(payload["files"]),
                              "files": payload["files"]}, ensure_ascii=False, indent=2))
            return 0
        if args.cmd == "probe":
            bill = probed_bill(args.files, args.operation)
            print(json.dumps({k: bill[k] for k in
                              ("out_trade_no", "amount", "pay_before", "file_count")},
                             ensure_ascii=False, indent=2))
            print("下一步：保存 Payment-Needed，完成付款后执行 license-complete。", file=sys.stderr)
            return 0
        result = (acknowledge if args.cmd == "ack" else validate)(args.files, args.ticket, args.operation)
        print(json.dumps(result["result"], ensure_ascii=False, indent=2))
        return 0
    except GateError as exc:
        print(f"闸口拒绝：{exc}", file=sys.stderr)
        return exc.exit_code
    except Exception as exc:
        print(f"闸口异常：{exc}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    raise SystemExit(_cli())
