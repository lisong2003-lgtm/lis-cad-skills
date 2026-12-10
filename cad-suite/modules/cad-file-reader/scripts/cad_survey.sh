#!/usr/bin/env bash
# 测绘要素识读：坐标标注配对、X/Y 轴习惯、坐标系、控制点与桩号。
exec python3 "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/run_cad.py" cad_survey "$@"
