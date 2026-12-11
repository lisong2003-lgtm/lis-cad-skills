#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cad-suite 安装状态检查（READY / PARTIAL / INCOMPLETE）。

cad-suite 的 SkillHub 发布包刻意不携带十二个模块源码。用户先装综合识图层，再按需
安装外部技能；因此“没装模块”不是包损坏，而是合法的 PARTIAL 起始状态。

退出码：
  0 = READY（十二模块齐全），或默认非严格模式下的 PARTIAL（尚无模块/仅缺可选扩展）
  1 = INCOMPLETE（已开始装模块但缺核心，或 --strict 下未装齐十二个）
  2 = 发布包自身损坏（manifest / extract / 登记脚本）
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

SUITE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SUITE / "scripts"))
import qty_dispatch as qd  # noqa: E402

CORE_MODULES = [
    "cad-file-reader", "tujian-suanliang", "zhuangshi-suanliang",
    "anzhuang-suanliang", "yuanlin-suanliang", "shizheng-suanliang",
    "gangjiegou-suanliang", "tufang-suanliang", "lis-skill-bus",
    "cad-clash-check",
]
OPTIONAL_MODULES = ["cad-block-explode", "industrial-drawing-reader"]
EXPECTED_MODULES = CORE_MODULES + OPTIONAL_MODULES
MIN_VERSIONS = {"cad-file-reader": (0, 41, 0), "lis-skill-bus": (0, 1, 11)}


def _version(skill_dir: Path) -> str:
    """读取已安装版本；优先 SkillHub 元数据，兼容上游 manifest 滞后。"""
    for name in ("_meta.json", "manifest.json"):
        try:
            data = json.loads((skill_dir / name).read_text(encoding="utf-8-sig"))
            if data.get("version"):
                return str(data["version"])
        except Exception:
            continue
    return ""


def _tuple(ver: str) -> tuple[int, ...]:
    out: list[int] = []
    for part in str(ver).split("."):
        digits = "".join(ch for ch in part if ch.isdigit())
        if not digits:
            break
        out.append(int(digits))
    return tuple(out) or (0,)


def _module_state() -> tuple[dict[str, Path | None], dict[str, list[str]]]:
    states: dict[str, Path | None] = {}
    diagnostics: dict[str, list[str]] = {}
    for name in EXPECTED_MODULES:
        root = qd.skill_dir(name)
        states[name] = root
        if root:
            continue
        # skill_dir() 会把“目录存在但入口缺失”也折叠成 None。这里补一轮诊断，
        # 告诉用户具体缺哪个文件，避免把半安装误报成完全未安装。
        missing_entries: list[str] = []
        for candidate in qd.sl.candidate_skill_dirs(name, suite_dir=SUITE):
            if not candidate.is_dir():
                continue
            missing = [rel for rel in qd.REQUIRED_ENTRY.get(name, ())
                       if not (candidate / rel).is_file()]
            if missing:
                missing_entries = missing
                break
        if missing_entries:
            diagnostics[name] = missing_entries
    return states, diagnostics


def _print_install_plan(missing: list[str]) -> None:
    print("\n安装计划（SkillHub namespace 示例）：")
    for name in missing:
        print(f"  skillhub install {name} --namespace user_43faedd6 --dir ~/.skillhub/skills")
    print("  支持普通目录、@namespace/slug 与 SKILLS_HOME 多根目录；可用 check_install.py 复核。")


def _check_suite_files(mf: dict) -> list[str]:
    fails: list[str] = []
    for rel in mf.get("scripts", []):
        if not (SUITE / rel).is_file():
            fails.append(f"manifest scripts 缺文件: {rel}")
    for key in ("skill_md", "runner", "pipeline", "dispatch", "check"):
        rel = (mf.get("entry") or {}).get(key)
        if rel and not (SUITE / rel).is_file():
            fails.append(f"entry.{key} 缺文件: {rel}")
    return fails


def _check_extract() -> list[str]:
    fails: list[str] = []
    sys.path.insert(0, str(SUITE / "extract"))
    for mod in ("normalize", "confidence", "merge_floor", "benchmark"):
        try:
            __import__(mod)
        except Exception as exc:  # noqa: BLE001
            fails.append(f"extract/{mod} import 失败: {exc}")
    if fails:
        return fails

    tests_dir = SUITE / "extract" / "tests"
    if not tests_dir.is_dir():
        print("[3] 发布包无 extract/tests，跳过自测（开发版会运行）")
        return []
    result = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests"],
        cwd=SUITE / "extract", capture_output=True, text=True, timeout=300,
    )
    tail = (result.stderr or result.stdout).strip().splitlines()
    ran = next((line for line in tail if line.startswith("Ran")), "Ran ?")
    if result.returncode:
        return [f"extract 自测失败（{ran}）"]
    print(f"[3] extract import + 自测 {ran} OK")
    return []


def _check_vendor(reader: Path | None) -> list[str]:
    if reader is None:
        return []
    vendor = reader / "vendor"
    if not vendor.is_dir():
        print("[2c] 无 vendor：发布包常态；首次识图前运行 reader 的 install_vendor.sh")
        return []
    minimum = {"ezdwg": 5, "ezdxf": 50, "fontTools": 50, "numpy": 50, "pyparsing": 5}
    bad: list[str] = []
    for package, min_py in minimum.items():
        directory = vendor / package
        count = sum(1 for _ in directory.rglob("*.py")) if directory.is_dir() else 0
        if count < min_py:
            bad.append(f"{package}={count}<{min_py}")
    if bad:
        return ["vendor 存在但残缺: " + "；".join(bad)]
    print("[2c] vendor 完整性 OK")
    return []


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="cad-suite 安装状态检查")
    parser.add_argument("--strict", action="store_true", help="十二模块必须全部安装")
    args = parser.parse_args(argv)

    try:
        mf = json.loads((SUITE / "manifest.json").read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        print(f"[1] manifest.json FAIL: {exc}")
        return 2
    print(f"[1] 发布包 manifest OK（v{mf.get('version')}）")
    suite_fails = _check_suite_files(mf)
    if suite_fails:
        for item in suite_fails:
            print("  -", item)
        print("\n❌ INCOMPLETE：发布包自身登记文件缺失")
        return 2

    states, diagnostics = _module_state()
    present = [name for name, root in states.items() if root]
    missing = [name for name, root in states.items() if not root]
    core_missing = [name for name in CORE_MODULES if name not in present]
    optional_missing = [name for name in OPTIONAL_MODULES if name not in present]

    if not present:
        print("[2] PARTIAL：尚未安装外部模块（发布包本身正常）")
        _print_install_plan(EXPECTED_MODULES)
    else:
        print(f"[2] 已定位 {len(present)}/{len(EXPECTED_MODULES)} 个模块")
        for name, root in states.items():
            if root:
                print(f"    {name}: {root}")
            elif diagnostics.get(name):
                print(f"    {name}: 目录存在但缺入口 {'、'.join(diagnostics[name])}")
            else:
                print(f"    {name}: 缺失")

    versions = {name: _version(root) if root else "" for name, root in states.items()}
    targets = {name: _tuple(str(ver)) for name, ver in (mf.get("source_versions") or {}).items()}
    thresholds = dict(MIN_VERSIONS)
    for name, need in targets.items():
        thresholds[name] = max(thresholds.get(name, (0,),), need)
    low = []
    for name, need in thresholds.items():
        if states.get(name) and _tuple(versions[name]) < need:
            low.append(f"{name} {versions[name] or '?'} < {'.'.join(map(str, need))}")
    if low:
        suite_fails.extend(low)
    elif states.get("cad-file-reader"):
        print(f"[2b] 版本门槛 OK（reader={versions['cad-file-reader']}，"
              f"bus={versions.get('lis-skill-bus') or '缺失'}）")

    extract_fails = _check_extract()
    suite_fails.extend(extract_fails)
    suite_fails.extend(_check_vendor(states.get("cad-file-reader")))

    # 模块完整性：qd.skill_dir() 已按 REQUIRED_ENTRY 验证过入口；这里再要求清单与说明。
    incomplete = []
    for name, root in states.items():
        if not root:
            continue
        if not (root / "SKILL.md").is_file():
            incomplete.append(f"{name}/SKILL.md")
        if name != "lis-skill-bus" and not (root / "manifest.json").is_file():
            incomplete.append(f"{name}/manifest.json")
    if incomplete:
        suite_fails.append("模块文件不完整: " + "；".join(incomplete))

    if suite_fails:
        print("\n❌ INCOMPLETE：发布包或已装模块有硬错误")
        for item in suite_fails:
            print("  -", item)
        return 1

    if core_missing and present:
        strict_note = "（--strict）" if args.strict else ""
        print(f"\n❌ INCOMPLETE{strict_note}：已开始安装模块，但核心模块不全")
        print("  缺核心: " + "、".join(core_missing))
        _print_install_plan(core_missing + optional_missing)
        return 1

    if not present:
        if args.strict:
            print("\n❌ INCOMPLETE：--strict 要求十二模块齐全")
            _print_install_plan(EXPECTED_MODULES)
            return 1
        print("\n⚠️ PARTIAL：发布包正常，外部模块尚未安装（默认不视为失败）")
        _print_install_plan(EXPECTED_MODULES)
        return 0

    if missing:
        status = "INCOMPLETE" if args.strict else "PARTIAL"
        print(f"\n{'❌' if args.strict else '⚠️'} {status}：十个核心模块齐全，"
              f"缺可选扩展 {'、'.join(missing) if missing else '无'}")
        _print_install_plan(missing)
        return 1 if args.strict else 0

    print("\n✅ READY：十二模块齐全、版本门槛与发布包自检通过")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
