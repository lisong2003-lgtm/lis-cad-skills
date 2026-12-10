#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成合成结构平面图 DXF（脱敏回归集的样本源）。

纯合成数据：梁 KL1-KL3、柱 KZ1-KZ3、图框、图名，无任何真实项目信息。
用途：
  1. scripts/regression_check.py 的固定输入（回归基线）
  2. 冒烟/演示（samples/ 目录不发布、不入付费包时亦可临时生成）

用法：
  python3 scripts/make_sample_dxf.py --out /tmp/sample_struct.dxf
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

SUITE = Path(__file__).resolve().parent.parent
VENDOR = SUITE / "modules" / "cad-file-reader" / "vendor"

BEAMS = [((20000, 20000), (380000, 20000), "KL1(3) 300x700"),
         ((20000, 60000), (380000, 60000), "KL2(2) 250x500"),
         ((100000, 20000), (100000, 120000), "KL3(1) 300x600")]
COLUMNS = [((100000, 20000), 600, "KZ1"),
           ((100000, 60000), 500, "KZ2"),
           ((200000, 60000), 600, "KZ3")]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True, help="输出 DXF 路径")
    a = ap.parse_args()

    # vendor 优先（便携包口径）；发布包不带 vendor，回退到环境里已装的 ezdxf
    if VENDOR.is_dir() and (VENDOR / "ezdxf").is_dir():
        sys.path.insert(0, str(VENDOR))
    else:
        import importlib.util
        if importlib.util.find_spec("ezdxf") is None:
            print("缺少 ezdxf：先跑 modules/cad-file-reader/scripts/install_vendor.sh，"
                  "或在当前环境 pip install ezdxf", file=sys.stderr)
            return 1
    import ezdxf  # noqa: E402

    doc = ezdxf.new("R2018", setup=True)
    doc.header["$INSUNITS"] = 4  # mm
    msp = doc.modelspace()

    msp.add_lwpolyline([(0, 0), (420000, 0), (420000, 297000), (0, 297000)],
                       close=True, dxfattribs={"layer": "图框"})
    t = msp.add_text("三层结构平面布置图", dxfattribs={"layer": "文字-图名", "height": 800})
    t.set_placement((20000, 280000))

    for p1, p2, label in BEAMS:
        msp.add_line(p1, p2, dxfattribs={"layer": "梁"})
        t = msp.add_text(label, dxfattribs={"layer": "文字-梁标注", "height": 400})
        t.set_placement(((p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2 + 3000))

    for (x, y), w, name in COLUMNS:
        msp.add_lwpolyline([(x - w / 2, y - w / 2), (x + w / 2, y - w / 2),
                            (x + w / 2, y + w / 2), (x - w / 2, y + w / 2)],
                           close=True, dxfattribs={"layer": "柱"})
        t = msp.add_text(f"{name} {w}x{w}", dxfattribs={"layer": "文字-柱标注", "height": 400})
        t.set_placement((x, y - w / 2 - 2000))

    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    doc.saveas(str(out))
    print(f"合成样本已生成：{out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
