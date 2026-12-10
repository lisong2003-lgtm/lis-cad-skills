#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""qty_dispatch.py — 契约派发层：识图产物 → cad-contract/v1 → 算量模块。

为什么需要这一层
----------------
0.3.x 的 s5 直接把 DWG 路径交给土建 `cad_quantity_pipeline.py`。从 tujian 0.9.42 /
anzhuang 0.4.36 / zhuangshi 0.9.34 / yuanlin 起的口径是 **contract-only**：

    cad-file-reader → cad-contract/v1 → lis-skill-bus → 算量技能

算量入口收到 DWG/DXF/DWT 会按入口闸门退出码 `23` 停止，不再本机解图。所以融合层
必须自己承担「把识图产物包成契约」这一步，否则升级后 s5 全军覆没。

本层只做三件事，不复制任何业务算法：
1. **包契约**：调用 cad-file-reader 自己的 `cad_statesync.wrap_v1()` 把 detail 产物
   封装成 `cad-contract/v1`，落盘给下游；有 bus 时顺带推送。
2. **派发**：按专业调用对应算量模块自己的入口（子进程，模块内一行不改）。
3. **翻译退出码**：20/21/22/23/24 统一翻译成 ok/skipped/degraded/unavailable + 原因，
   绝不把「没跑」写成「通过」。

模块定位与环境变量
------------------
入口闸门 `entry_gate.py` 默认先找 Codex 技能目录，再找 Claude 技能目录，只有
cad-file-reader 才额外回落到 `~/.workbuddy/skills/*/`。融合包里模块都在
`modules/`，所以这里显式注入：

    CAD_FILE_READER_HOME=modules/cad-file-reader
    SKILLBUS_HOME=modules/lis-skill-bus

这样 cad-suite 用哪份模块就派哪份，不受机器上其它旧安装干扰。

红线
----
- 图纸字节不出机；契约与报告只落本机。
- 任何结果 `final_quantity=false`，算量模块自己也会再标一次。
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import skill_locator as sl

SUITE_DIR = Path(__file__).resolve().parents[1]


def resolve_modules() -> Path:
    """模块目录解析：显式父目录 → 包内 modules/ → 任意支持安装形态。

    ``CAD_SUITE_MODULES`` 仍保留，用于作者/服务端一次性指定十二个模块的共同父目录。
    用户单独安装到 SkillHub ``@namespace/<slug>`` 时，则以每个技能自己的目录解析
    结果为准，不能假设十二个模块共享同一个父目录。
    """
    env = os.environ.get("CAD_SUITE_MODULES", "").strip()
    if env:
        parent = Path(env).expanduser()
        if (parent / "cad-file-reader").is_dir():
            return parent
    local = SUITE_DIR / "modules"
    if (local / "cad-file-reader").is_dir():
        return local
    reader = sl.find_skill_dir("cad-file-reader", suite_dir=SUITE_DIR,
                               required=("scripts/cad_scan.py",))
    return reader.parent if reader else local


MODULES = resolve_modules()

# 入口闸门的门槛，与各算量技能 SKILL.md 的退出码表保持一致
READER_MIN = "0.41.0"
BUS_MIN = "0.1.11"

# 算量技能统一退出码 → 融合层阶段状态
EXIT_MAP: dict[int, tuple[str, str]] = {
    0: ("ok", ""),
    20: ("unavailable", f"缺 cad-file-reader (>={READER_MIN})，按入口闸门 20 停止"),
    21: ("unavailable", f"缺 lis-skill-bus (>={BUS_MIN})，按入口闸门 21 停止"),
    22: ("degraded", "契约无效（版本/结构/来源/哈希/单位不一致），需回 cad-file-reader 重新生成"),
    23: ("skipped", "直接传了 DWG/DXF/DWT；本链路只吃 cad-contract/v1，不做本机解图"),
    24: ("degraded", "契约证据不足，或只有手工来源却要求正式量"),
}

# 专业 → (reader 识图包脚本, 产物子目录名)
SPECIALTY_PACKS: dict[str, tuple[str, str]] = {
    "municipal": ("cad_municipal_geometry.py", "municipal"),
    "steel": ("cad_steel_geometry.py", "steel"),
    "landscape": ("cad_landscape_geometry.py", "landscape"),
    "mep": ("cad_mep_geometry.py", "mep"),
    "structural": ("cad_structural_geometry.py", "structural"),
}


# ---------------------------------------------------------------- 基础

REQUIRED_ENTRY = {
    "cad-file-reader": ("scripts/cad_scan.py", "scripts/install_vendor.sh", "scripts/cad_statesync.py"),
    "lis-skill-bus": ("SKILL.md",),
    "cad-clash-check": ("scripts/clash_engine.py", "scripts/clash_adapt.py"),
    "tujian-suanliang": ("scripts/qty_core.py",),
    "zhuangshi-suanliang": ("scripts/decor_qty.py",),
    "anzhuang-suanliang": ("scripts/mep_scan.py", "scripts/mep_plan.py"),
    "yuanlin-suanliang": ("scripts/yuanlin_qty.py",),
    "shizheng-suanliang": ("scripts/municipal_qty.py",),
    "gangjiegou-suanliang": ("scripts/steel_tonnage.py",),
    "tufang-suanliang": ("scripts/earthwork_contract.py",),
    "cad-block-explode": ("scripts/cad_block_explode.py",),
    "industrial-drawing-reader": ("SKILL.md",),
}


def skill_dir(name: str) -> Path | None:
    """按统一优先级定位一个模块根，兼容 SkillHub 命名空间安装。"""
    return sl.find_skill_dir(name, suite_dir=SUITE_DIR,
                             required=REQUIRED_ENTRY.get(name, ()))


def module_scripts(name: str) -> Path | None:
    root = skill_dir(name)
    path = root / "scripts" if root else None
    return path if path and path.is_dir() else None


def child_env() -> dict[str, str]:
    """给所有子进程注入模块定位变量，避开机器上的旧安装。"""
    env = os.environ.copy()
    reader = skill_dir("cad-file-reader")
    bus = skill_dir("lis-skill-bus")
    clash = skill_dir("cad-clash-check")
    if reader:
        env["CAD_FILE_READER_HOME"] = str(reader)
    if bus:
        env["SKILLBUS_HOME"] = str(bus)
    if clash:
        env["CAD_CLASH_CHECK_HOME"] = str(clash)
    extra = [str(p) for p in ((reader / "scripts") if reader else None,
                                (bus / "lib") if bus else None) if p and p.is_dir()]
    if extra:
        env["PYTHONPATH"] = os.pathsep.join(extra + [env.get("PYTHONPATH", "")]).strip(os.pathsep)
    return env


def run(cmd: list[str], timeout: float = 1800.0) -> dict[str, Any]:
    """跑子进程，把退出码翻译成融合层状态，永不抛异常。"""
    started = time.time()
    try:
        cp = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout,
                            env=child_env())
    except subprocess.TimeoutExpired:
        return {"status": "degraded", "code": -1, "elapsed": round(time.time() - started, 2),
                "error": f"超时 {timeout:.0f}s", "stdout": "", "stderr": ""}
    except Exception as exc:  # noqa: BLE001 解释器缺失等
        return {"status": "unavailable", "code": -1, "elapsed": round(time.time() - started, 2),
                "error": f"{type(exc).__name__}: {exc}", "stdout": "", "stderr": ""}
    code = cp.returncode
    status, reason = EXIT_MAP.get(code, ("degraded", f"退出码 {code}"))
    tail = (cp.stderr or cp.stdout or "").strip().splitlines()
    last = tail[-1].strip() if tail else ""
    # 闸门码（20-24）有固定语义，直接用；其余是各技能自己的退出码，
    # 把最后一行输出附在原因后面，别让人只看到「退出码 3」猜半天。
    error = "" if code == 0 else (f"{reason}：{last}" if (reason and last and code not in EXIT_MAP)
                                  else reason or last)
    return {
        "status": status, "code": code, "elapsed": round(time.time() - started, 2),
        "error": error,
        "stdout": cp.stdout or "", "stderr": cp.stderr or "",
    }


# ---------------------------------------------------------------- 包契约

def _reader_path() -> Path:
    scripts = module_scripts("cad-file-reader")
    if not scripts:
        raise FileNotFoundError("modules/cad-file-reader/scripts 不存在")
    return scripts


def build_contract(detail: Path, out: Path, *, source_file: Path | None = None,
                   project: str = "", building: str = "", floor: str = "",
                   specialty: str = "土建", drawing_unit: str = "") -> dict[str, Any]:
    """把 cad_scan 的 detail 产物封装成 cad-contract/v1 并落盘。

    直接调用 cad-file-reader 自己的 `cad_statesync.wrap_v1()`，不自己拼契约结构——
    契约字段、置信档位、哈希口径都归 reader 所有，融合层只负责搬运。
    """
    scripts = _reader_path()
    sys.path.insert(0, str(scripts))
    try:
        import cad_statesync as cs  # type: ignore
    finally:
        # 不长期污染 sys.path；模块对象已导入，后续调用不需要路径
        try:
            sys.path.remove(str(scripts))
        except ValueError:
            pass

    try:
        detail_doc = json.loads(Path(detail).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return {"status": "degraded", "error": f"detail 读取失败：{exc}", "contract": None}

    if isinstance(detail_doc, dict) and detail_doc.get("schema") == "cad-contract/v1":
        entry = detail_doc  # 已经是契约，原样复用
        how = "reuse"
    else:
        try:
            entry = cs.wrap_v1(
                detail_doc, project=project, building=building, floor=floor,
                zone="", room="", specialty=specialty, tag_source="file",
                source_file=str(source_file) if source_file else None,
                skill="cad-file-reader", review_required=False,
                unit_override=drawing_unit,
            )
        except Exception as exc:  # noqa: BLE001 契约校验失败等
            return {"status": "degraded", "error": f"wrap_v1 失败：{exc}", "contract": None}
        how = "wrap"

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(entry, ensure_ascii=False, indent=2), encoding="utf-8")
    contract_inner = entry.get("contract") if isinstance(entry.get("contract"), dict) else {}
    return {
        "status": "ok", "contract": out, "how": how,
        "contract_id": entry.get("contract_id") or contract_inner.get("contract_id") or "",
        "source_sha256": (contract_inner.get("source") or {}).get("sha256")
        if isinstance(contract_inner.get("source"), dict) else entry.get("source_sha256", ""),
        "final_quantity": False,
    }


def push_bus(contract: Path, *, project: str = "", building: str = "", floor: str = "",
             specialty: str = "土建") -> dict[str, Any]:
    """把已落盘的契约推给 lis-skill-bus（可选；bus 缺失时如实降级，不影响本机链路）。"""
    scripts = module_scripts("cad-file-reader")
    script = scripts / "cad_statesync.py" if scripts else None
    if not script or not script.is_file():
        return {"status": "unavailable", "error": "cad_statesync.py 不存在"}
    if not module_scripts("lis-skill-bus"):
        return {"status": "unavailable", "error": "modules/lis-skill-bus 不存在"}
    cmd = [sys.executable, str(script), "push", "--entry-file", str(contract),
           "--project", project or "", "--specialty", specialty, "--skill", "cad-file-reader"]
    if building:
        cmd += ["--building", building]
    if floor:
        cmd += ["--floor", floor]
    return run(cmd, timeout=180)


# ---------------------------------------------------------------- 专业派发

def run_pack(specialty: str, details: list[Path], out_dir: Path) -> dict[str, Any]:
    """调用 cad-file-reader 的专业识图包，产出该专业的 cad-*-geometry 契约。"""
    pack = SPECIALTY_PACKS.get(specialty)
    if not pack:
        return {"status": "skipped", "error": f"未知专业 {specialty}", "products": []}
    script_name, sub = pack
    scripts = module_scripts("cad-file-reader")
    script = scripts / script_name if scripts else None
    if not script or not script.is_file():
        return {"status": "unavailable", "error": f"{script_name} 不存在", "products": []}
    if not details:
        return {"status": "skipped", "error": "没有 detail 产物可派发", "products": []}
    target = out_dir / sub
    target.mkdir(parents=True, exist_ok=True)
    result = run([sys.executable, str(script), *[str(p) for p in details],
                  "--out-dir", str(target)])
    products = sorted(target.glob("*.json"))
    if result["status"] == "ok" and not products:
        result["status"] = "degraded"
        result["error"] = "识图包没有产出 JSON"
    result["products"] = products
    result["out_dir"] = target
    return result


def _out_prefix(out_dir: Path, stem: str, sub: str) -> Path:
    target = out_dir / sub
    target.mkdir(parents=True, exist_ok=True)
    return target / stem


def qty_tujian(contract: Path, out_dir: Path, stem: str, *,
               floor_label: str = "", slab_mm: float | None = None,
               story_height_mm: float = 3600.0) -> dict[str, Any]:
    scripts = module_scripts("tujian-suanliang")
    script = scripts / "qty_core.py" if scripts else None
    if not script or not script.is_file():
        return {"status": "unavailable", "error": "tujian qty_core.py 不存在"}
    out = _out_prefix(out_dir, stem, "qty")
    cmd = [sys.executable, str(script), "floor", str(contract),
           # 等号形式：图框标题常以 "-0.050" 这类负号开头，空格分隔会被当成选项
           f"--floor-label={floor_label or stem}",
           "-o", str(out),
           f"--story-height-mm={story_height_mm}"]
    if slab_mm:
        cmd.append(f"--slab-thickness-mm={slab_mm}")
    result = run(cmd)
    result["report"] = out.with_suffix(".json")
    if not result["report"].exists():
        result["report"] = out.parent / "quantity_report.json"
    result["out"] = out
    return result


def qty_shizheng(contract: Path, out_dir: Path, stem: str) -> dict[str, Any]:
    scripts = module_scripts("shizheng-suanliang")
    script = scripts / "municipal_qty.py" if scripts else None
    if not script or not script.is_file():
        return {"status": "unavailable", "error": "shizheng municipal_qty.py 不存在"}
    prefix = _out_prefix(out_dir / "qty", stem, "shizheng")
    result = run([sys.executable, str(script), str(contract), "--out-prefix", str(prefix)])
    result["out"] = prefix
    return result


def qty_gangjiegou(contract: Path, out_dir: Path, stem: str) -> dict[str, Any]:
    scripts = module_scripts("gangjiegou-suanliang")
    script = scripts / "steel_tonnage.py" if scripts else None
    if not script or not script.is_file():
        return {"status": "unavailable", "error": "gangjiegou steel_tonnage.py 不存在"}
    prefix = _out_prefix(out_dir / "qty", stem, "steel")
    result = run([sys.executable, str(script), str(contract), "--out-prefix", str(prefix)])
    result["out"] = prefix
    return result


def qty_yuanlin(landscape: Path, out_dir: Path, stem: str) -> dict[str, Any]:
    scripts = module_scripts("yuanlin-suanliang")
    script = scripts / "yuanlin_qty.py" if scripts else None
    if not script or not script.is_file():
        return {"status": "unavailable", "error": "yuanlin yuanlin_qty.py 不存在"}
    target = out_dir / "qty" / f"yuanlin_{stem}"
    target.mkdir(parents=True, exist_ok=True)
    result = run([sys.executable, str(script), "--landscape", str(landscape),
                  "--out-dir", str(target)])
    result["out"] = target
    return result


def qty_anzhuang(contract: Path, out_dir: Path, stem: str) -> dict[str, Any]:
    """安装分两步：mep_scan 吃契约出平面扫描，mep_plan 再出概算底稿。"""
    scripts = module_scripts("anzhuang-suanliang")
    if not scripts:
        return {"status": "unavailable", "error": "modules/anzhuang-suanliang 不存在"}
    scan_script = scripts / "mep_scan.py"
    plan_script = scripts / "mep_plan.py"
    if not scan_script.is_file() or not plan_script.is_file():
        return {"status": "unavailable", "error": "mep_scan.py / mep_plan.py 不存在"}
    target = out_dir / "qty" / f"mep_{stem}"
    target.mkdir(parents=True, exist_ok=True)
    scan_json = target / "mep_scan.json"
    scanned = run([sys.executable, str(scan_script), str(contract),
                   "--contract", "--out", str(scan_json)])
    if scanned["status"] != "ok" or not scan_json.exists():
        scanned["stage"] = "mep_scan"
        return scanned
    prefix = target / "mep"
    planned = run([sys.executable, str(plan_script), "--scan", str(scan_json),
                   "--out-prefix", str(prefix)])
    planned["stage"] = "mep_plan"
    planned["scan"] = scan_json
    planned["out"] = prefix
    return planned


DISPATCHERS = {
    "tujian": qty_tujian,
    "shizheng": qty_shizheng,
    "gangjiegou": qty_gangjiegou,
    "yuanlin": qty_yuanlin,
    "anzhuang": qty_anzhuang,
}

# 专业键（识图包口径）→ 派发函数键（算量技能口径）。
# 两套命名不同：识图侧叫 municipal/steel/landscape/mep/structural，
# 算量侧叫 shizheng/gangjiegou/yuanlin/anzhuang/tujian，写死映射避免拼错。
SPECIALTY_ENTRY = {
    "structural": "tujian",
    "municipal": "shizheng",
    "steel": "gangjiegou",
    "landscape": "yuanlin",
    "mep": "anzhuang",
}


def dispatch(specialty: str, *, contract: Path | None = None, product: Path | None = None,
             out_dir: Path, stem: str, **kw) -> dict[str, Any]:
    """按专业把契约交给对应算量模块；装饰走表格入口，这里如实标需要表格。"""
    if specialty == "zhuangshi":
        return {"status": "skipped",
                "error": "装饰算量只收房间/做法表（decor_qty.py --input），融合层不代造表格",
                "needs_table": True}
    entry = SPECIALTY_ENTRY.get(specialty)
    fn = DISPATCHERS.get(entry or "")
    if not fn:
        return {"status": "skipped", "error": f"专业 {specialty} 暂无批量算量终点"}
    try:
        if entry == "yuanlin":
            if not product:
                return {"status": "degraded", "error": "缺 landscape 契约产物"}
            return qty_yuanlin(product, out_dir, stem, **kw)
        if not contract:
            return {"status": "degraded", "error": "缺 cad-contract/v1 契约"}
        return fn(contract, out_dir, stem, **kw)
    except TypeError as exc:
        return {"status": "degraded", "error": f"派发参数不匹配：{exc}"}
