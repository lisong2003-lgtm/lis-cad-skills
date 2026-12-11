#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成 SkillHub 发布暂存包（dist/，纯文本）。

口径（既定约定）：SkillHub 只收文本文件，发布轻量包；vendor 依赖由
modules/cad-file-reader/scripts/install_vendor.sh 在用户机上锁版本补齐。

产出：
  dist/cad-suite/                综合识图层 + 文档（明确排除 modules/ 与 vendor 二进制）
  dist/<module>/ ×12             十二个模块独立轻量包（更新原 slug 用）

校验：dist 内所有文件必须可按 UTF-8 解码（二进制混入即报错）。
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

SUITE = Path(__file__).resolve().parent.parent
DIST = SUITE / "dist"

TEXT_EXT = {".py", ".md", ".json", ".sh", ".txt", ".yml", ".yaml", ".toml",
            ".csv", ".xml", ".html", ".css", ".js", ".mjs", ".pyi", ".cfg", ".ini"}
EXCLUDE_DIRS = {"vendor", "__pycache__", ".pytest_cache", "dist", ".git",
                ".venv", ".venv311", "node_modules", "tests"}
EXCLUDE_SUFFIX = {".so", ".whl", ".zip", ".png", ".jpg", ".jpeg", ".pdf",
                  ".dwg", ".dxf", ".dwt", ".bin", ".ico", ".icns",
                  ".db", ".log", ".jsonl"}
# 文件名前缀排除：生产/沙箱凭证（.alipay-*.json）绝不进包
EXCLUDE_NAME_PREFIX = {".alipay-"}

# 已废弃文件：与外部服务端 main.py 冲突且无支付协议，发布包剔除
DEPRECATED_FILES = {"scripts/serve_pay.py"}

# 8A 付费边界（2026-11-18 用户裁定）：发布包不含本地模块与自建路径，
# 识图算量在服务端执行，买家只拿云端结果
EXCLUDE_DIRS = EXCLUDE_DIRS | {"modules"}
DEPRECATED_FILES = DEPRECATED_FILES | {
    "scripts/resync_modules.py",
    "scripts/tests/test_resync_modules.py",
}


def _is_excluded(rel) -> bool:
    if any(part in EXCLUDE_DIRS for part in rel.parts):
        return True
    if rel.name.startswith(tuple(EXCLUDE_NAME_PREFIX)):
        return True
    if "/".join(rel.parts) in DEPRECATED_FILES:
        return True
    return False

MODULES = ["cad-file-reader", "tujian-suanliang", "zhuangshi-suanliang",
           "anzhuang-suanliang", "yuanlin-suanliang", "shizheng-suanliang",
           "gangjiegou-suanliang", "lis-skill-bus", "cad-clash-check",
           "tufang-suanliang", "cad-block-explode", "industrial-drawing-reader"]


def copy_text_only(src: Path, dst: Path) -> tuple[int, int]:
    """递归拷贝文本文件，返回 (文件数, 跳过数)。"""
    n, skipped = 0, 0
    for p in src.rglob("*"):
        rel = p.relative_to(src)
        if _is_excluded(rel):
            continue
        if p.is_dir():
            continue
        if p.suffix.lower() in EXCLUDE_SUFFIX:
            skipped += 1
            continue
        if p.suffix.lower() not in TEXT_EXT:
            skipped += 1
            continue
        try:
            p.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            skipped += 1
            continue
        target = dst / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, target)
        n += 1
    return n, skipped


def main() -> int:
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir(parents=True)

    # 1) cad-suite 综合识图层（不含 modules 文本；模块各自独立发布/安装）
    n, s = copy_text_only(SUITE, DIST / "cad-suite")
    print(f"dist/cad-suite: {n} 文本文件，跳过 {s} 个非文本")

    # 2) 十二个模块独立包
    for m in MODULES:
        n, s = copy_text_only(SUITE / "modules" / m, DIST / m)
        print(f"dist/{m}: {n} 文本文件，跳过 {s} 个非文本")

    # 3) 校验：dist 内不允许混入非文本
    bad = [str(p) for p in DIST.rglob("*")
           if p.is_file() and p.suffix.lower() not in TEXT_EXT]
    if bad:
        print("❌ dist 混入非文本文件：", bad[:10], file=sys.stderr)
        return 1

    total = sum(1 for _ in DIST.rglob("*") if _.is_file())
    size = sum(p.stat().st_size for p in DIST.rglob("*") if p.is_file())
    print(f"\n暂存完成：dist/ 共 {total} 文件，{size/1024/1024:.1f} MB（纯文本）")
    print("提示：cad-suite 轻量包不含 modules；先安装十二个模块，再运行 "
          "python3 scripts/check_install.py 查看 READY/PARTIAL 状态")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
