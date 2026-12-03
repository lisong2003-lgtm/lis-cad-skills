#!/usr/bin/env bash
# cad_triage.sh — 图纸目录体检：一条命令看清哪些图能直读、哪些是天正空壳要 T3。
exec python3 "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/run_cad.py" cad_triage "$@"
