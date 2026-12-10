#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""统一解析 cad-suite 外部模块的安装位置。

支持四种真实安装形态，避免只认单一工具的技能目录：

1. 显式环境变量，值可以是技能根、技能根下的 ``scripts``，或包含技能目录的父目录；
2. 开发/融合包内的 ``modules/<slug>``；
3. 普通技能目录 ``<base>/<slug>``；
4. SkillHub 命名空间目录 ``<base>/@namespace/<slug>``。

``SKILLS_HOME`` 可给一个或多个技能根（用 ``os.pathsep`` 分隔）。标准位置只用于
查找，不创建目录、不修改安装、不联网。
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Iterable

SKILL_ENV = {
    "cad-file-reader": "CAD_FILE_READER_HOME",
    "lis-skill-bus": "SKILLBUS_HOME",
    "cad-clash-check": "CAD_CLASH_CHECK_HOME",
}


def _env_paths(name: str) -> list[Path]:
    out: list[Path] = []
    raw = os.environ.get(SKILL_ENV.get(name, ""), "").strip()
    if not raw:
        return out
    p = Path(raw).expanduser()
    out.append(p)
    if p.name == "scripts":
        out.append(p.parent)
    out.append(p / name)
    if p.is_dir():
        try:
            out.extend(sorted(p.glob("@*/" + name)))
        except OSError:
            pass
    return out


def _base_roots(suite_dir: Path, extra_roots: Iterable[Path]) -> list[Path]:
    """返回技能根候选；显式 ``SKILLS_HOME`` 必须压过机器上的旧安装。"""
    roots = [suite_dir / "modules", suite_dir.parent]
    raw_homes = os.environ.get("SKILLS_HOME", "").strip()
    roots.extend(Path(p).expanduser() for p in raw_homes.split(os.pathsep) if p.strip())
    roots.extend(Path(p).expanduser() for p in extra_roots)
    roots.extend([
        Path.cwd() / "skills",
        Path.cwd(),
        Path.home() / ".skillhub" / "skills",
        Path.home() / ".workbuddy" / "skills",
        Path.home() / ".codex" / "skills",
        Path.home() / ".agents" / "skills",
        Path.home() / ".claude" / "skills",
        Path.home() / "Documents" / "GitHub" / "lis-cad-skills",
    ])
    return roots


def candidate_skill_dirs(name: str, *, suite_dir: Path,
                         extra_roots: Iterable[Path] = ()) -> list[Path]:
    """返回去重后的技能根候选；顺序即解析优先级。"""
    cands = _env_paths(name)
    for base in _base_roots(suite_dir, extra_roots):
        cands.append(base / name)
        if base.is_dir():
            try:
                cands.extend(sorted(base.glob("@*/" + name)))
            except OSError:
                continue
    seen: set[str] = set()
    out: list[Path] = []
    for p in cands:
        try:
            key = str(p.resolve())
        except OSError:
            key = str(p)
        if key in seen:
            continue
        seen.add(key)
        out.append(p)
    return out


def find_skill_dir(name: str, *, suite_dir: Path, required: Iterable[str] = (),
                   extra_roots: Iterable[Path] = ()) -> Path | None:
    """找到满足 ``required`` 相对文件检查的技能根；找不到返回 None。"""
    need = tuple(required)
    for root in candidate_skill_dirs(name, suite_dir=suite_dir, extra_roots=extra_roots):
        try:
            if not root.is_dir():
                continue
            if all((root / rel).is_file() for rel in need):
                return root.resolve()
        except OSError:
            continue
    return None
