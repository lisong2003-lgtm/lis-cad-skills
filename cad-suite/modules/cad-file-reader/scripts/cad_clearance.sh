#!/usr/bin/env bash
# 间距候选：设备编号点间距、设备到围墙/红线/道路边线的最近距离。
exec python3 "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/run_cad.py" cad_clearance "$@"
