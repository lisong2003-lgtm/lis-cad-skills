#!/usr/bin/env bash
# 土方算量前置体检：方格网/等高线/断面/高程点识别 + 能不能算 + 缺什么。
exec python3 "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/run_cad.py" cad_earthwork "$@"
