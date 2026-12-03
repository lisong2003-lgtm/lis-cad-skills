#!/usr/bin/env bash
# cad_oda_install.sh — 检查 / 自动安装 ODA File Converter（DWG→DXF 转换器，天正图必需）。
exec python3 "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/run_cad.py" cad_oda_install "$@"
