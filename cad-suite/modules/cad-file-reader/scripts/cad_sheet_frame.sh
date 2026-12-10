#!/usr/bin/env bash
# 图幅切分入口（按图签定位每张图，输出图号/图名/实体数/范围/幅面）。
exec python3 "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/run_cad.py" cad_sheet_frame "$@"
