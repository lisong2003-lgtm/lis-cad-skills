#!/usr/bin/env bash
# cad_tch.sh — 天正(TCH)图纸识读：判定是不是天正图、各类对象有多少、代理段里的标注文字。
exec python3 "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/run_cad.py" cad_tch "$@"
