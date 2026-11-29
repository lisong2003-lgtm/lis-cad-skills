#!/usr/bin/env bash
# 施工段划分依据盘点：后浇带/伸缩缝/沉降缝/施工缝在哪、几条（不判该分几段）。
exec python3 "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/run_cad.py" cad_construction_joint "$@"
