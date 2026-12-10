#!/usr/bin/env bash
# 天正(TCH)图识读通道：--gate 快速判定 / 完整模式出报告 / --env 查本机转换工具。
# 与 cad_scan.sh 同构：只做一层转发，真源在 run_cad.py 的分发表。
exec python3 "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/run_cad.py" cad_tch "$@"
