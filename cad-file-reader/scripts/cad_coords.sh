#!/usr/bin/env bash
# 坐标提取：把总平图/坐标图里的点位与标注提成坐标表（北坐标、东坐标、高程）。
exec python3 "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/run_cad.py" cad_coords "$@"
