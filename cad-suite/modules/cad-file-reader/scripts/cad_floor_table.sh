#!/usr/bin/env bash
# 楼层表提取：从结构图「层高表」抄出层号/标高/层高（不校验、不推规范）。
exec python3 "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/run_cad.py" cad_floor_table "$@"
