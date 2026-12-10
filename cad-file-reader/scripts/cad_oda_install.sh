#!/usr/bin/env bash
# ODA File Converter 检查与安装（DWG→DXF 唯一能保住代理对象与块名的通道）。
exec python3 "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/run_cad.py" cad_oda_install "$@"
