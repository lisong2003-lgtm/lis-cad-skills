#!/usr/bin/env bash
# 高程通道体检（Z 定性 + 单位 + 坐标系）：土方与测绘的前置判定。
exec python3 "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/run_cad.py" cad_elevation "$@"
